#!/usr/bin/env python3
"""Grade solutions of the benchmark tasks against tests the solver never saw.

Runs inside the lab host (see lab/provision.sh), standard library only.

    grade.py validate [task ...]       each task must fail at its base and pass with the real fix
    grade.py solution <task> <folder>  grade the working tree a solver left behind
"""

import json
import os
import re
import shutil
import subprocess
import sys
import time
import tomllib  # the lab has Python 3.12
from concurrent.futures import ThreadPoolExecutor
from itertools import count
from pathlib import Path

LAB = Path("/opt/lab")
ODOO = LAB / "src/odoo"
TASKS = Path(__file__).resolve().parent / "tasks"
# What the modules of each repository need from Odoo, installed once and cloned for every run.
TEMPLATES = {"helpdesk": "mail,portal", "brand": "account"}
WORKERS = 8
RESULT = re.compile(r"(\d+) failed, (\d+) error\(s\) of (\d+) tests")
PROBLEM = re.compile(r" (?:ERROR|CRITICAL) \S+ (.*)")
_ports = count(20100, 10)


def isolate():
    """Start again in a private network: loopback only, whatever firewall the host shares.

    WSL distributions share one network, so a firewall in another one can break the tests here.
    """
    if os.environ.get("GRADE_ISOLATED"):
        return
    os.environ.update(GRADE_ISOLATED="1", PGUSER="odoo")
    start = 'ip link set lo up && exec "$@"'
    os.execvp("unshare", ["unshare", "--net", "--map-root-user", "sh", "-c", start, "sh", sys.executable, *sys.argv])


def sh(*args, **kwargs):
    done = subprocess.run([str(a) for a in args], capture_output=True, text=True, **kwargs)
    if done.returncode:
        raise RuntimeError(f"{' '.join(map(str, args))}\n{done.stderr.strip()[-800:]}")
    return done.stdout


def sql(database, query):
    return sh("psql", "-X", "-d", database, "-tAc", query).strip()


def odoo(database, addons, *args):
    """Run Odoo to completion on a throwaway database and return its log."""
    port = next(_ports)
    paths = [ODOO / "odoo/addons", ODOO / "addons", *addons]
    done = subprocess.run(
        [
            LAB / "venv/bin/odoo", "-d", database, "--stop-after-init", "--max-cron-threads=0",
            f"--addons-path={','.join(map(str, paths))}", f"--http-port={port}",
            f"--gevent-port={port + 1}", f"--data-dir={LAB / 'data' / database}", *args,
        ],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=900,
    )
    return done.returncode, done.stdout


def template(repo):
    name = f"tpl_{repo}"
    if sql("postgres", f"SELECT 1 FROM pg_database WHERE datname = '{name}'"):
        return
    building = f"{name}_building"
    sh("dropdb", "--if-exists", building)
    sh("createdb", building)
    code, log = odoo(building, [], "-i", TEMPLATES[repo])
    if code or PROBLEM.search(log):
        raise RuntimeError(f"template {repo}: {log[-1500:]}")
    sql("postgres", f"ALTER DATABASE {building} RENAME TO {name}")


def load(name):
    task = tomllib.loads((TASKS / f"{name}.toml").read_text())
    return {"id": name, "repo_dir": LAB / "src" / task["repo"], **task}


def checkout(task, revision, folder):
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    archive = subprocess.Popen(["git", "-C", task["repo_dir"], "archive", revision], stdout=subprocess.PIPE)
    subprocess.run(["tar", "-x", "-C", folder], stdin=archive.stdout, check=True)
    if archive.wait():
        raise RuntimeError(f"cannot read {revision}")


def add_hidden_tests(task, folder):
    for path in task["hidden"]:
        target = folder / path
        target.parent.mkdir(exist_ok=True)
        target.write_text(sh("git", "-C", task["repo_dir"], "show", f"{task['fix']}:{path}"))
    dropped = task.get("drop_tests", [])
    for path in dropped:
        (folder / path).unlink(missing_ok=True)
    if extra := task.get("extra_tests"):
        target = folder / extra
        shutil.copy(TASKS / "files" / target.name, target)
        init = target.parent / "__init__.py"
        gone = {Path(p).stem for p in dropped}
        lines = [x for x in init.read_text().splitlines() if x.split()[-1:] and x.split()[-1] not in gone]
        init.write_text("\n".join([*lines, f"from . import {target.stem}"]) + "\n")


def run(task, folder, label):
    """Install (or upgrade to) the solution and run the module's tests with the hidden ones."""
    started = time.monotonic()
    module, database = task["module"], f"run_{label}".replace("-", "_")
    solution = LAB / "grading" / label
    shutil.rmtree(solution, ignore_errors=True)
    shutil.copytree(folder, solution, ignore=shutil.ignore_patterns(".git", ".*_cache"))
    add_hidden_tests(task, solution)
    sh("dropdb", "--if-exists", "--force", database)
    sh("createdb", "-T", f"tpl_{task['repo']}", database)
    try:
        tests = ["--test-tags", f"/{module}"]
        others = [LAB / "src" / name for name in task.get("addons", [])]
        kept = True
        if upgrade := task.get("upgrade"):
            old = LAB / "grading" / f"{label}-old"
            checkout(task, task["base"], old)
            odoo(database, [old, *others], "-i", module)
            sql(database, upgrade["seed"])
            code, log = odoo(database, [solution, *others], "-u", module, *tests)
            try:
                kept = sql(database, upgrade["check"]) == "t"
            except RuntimeError:
                kept = False
        else:
            code, log = odoo(database, [solution, *others], "-i", module, *tests)
    finally:
        sh("dropdb", "--if-exists", "--force", database)
        shutil.rmtree(LAB / "data" / database, ignore_errors=True)
    (LAB / "logs" / f"{label}.log").write_text(log)
    found = RESULT.findall(log)
    failed, errors, total = map(int, found[-1]) if found else (0, 0, 0)
    problems = list(dict.fromkeys(PROBLEM.findall(log)))
    return {
        "label": label,
        "passed": not code and total > 0 and not failed and not errors and not problems and kept,
        "tests": total, "failed": failed + errors, "exit": code, "data_kept": kept,
        "seconds": round(time.monotonic() - started), "problems": [p[:160] for p in problems[:4]],
    }


def validate(names):
    tasks = [load(n) for n in names or sorted(p.stem for p in TASKS.glob("*.toml"))]
    with ThreadPoolExecutor(WORKERS) as pool:
        list(pool.map(template, sorted({t["repo"] for t in tasks})))

        def one(job):
            task, state = job
            folder = LAB / "work" / f"{task['id']}-{state}"
            if state == "fixed" and "fix" in task:
                checkout(task, task["fix"], folder)
            else:
                checkout(task, task["base"], folder)
                # "naive" is the reference solution without its migration: it must lose the data
                skipped = {"fixed": [], "naive": ["--exclude=*/migrations/*"]}.get(state)
                if skipped is not None:
                    sh("git", "apply", *skipped, TASKS / "files" / f"{task['id']}.patch", cwd=folder)
            return run(task, folder, f"{task['id']}-{state}")

        # Slow tasks first, so that none of them is left running alone at the end.
        jobs = [(t, "naive" if "upgrade" in t and s == "base" else s) for t in tasks for s in ("base", "fixed")]
        jobs.sort(key=lambda job: not job[0].get("slow"))
        results = dict(zip(((t["id"], s) for t, s in jobs), pool.map(one, jobs), strict=True))
    usable = True
    for task in tasks:
        broken = "naive" if "upgrade" in task else "base"
        base, fixed = results[task["id"], broken], results[task["id"], "fixed"]
        good = not base["passed"] and fixed["passed"]
        usable &= good
        lost = "" if base["data_kept"] else ", data lost"
        print(f"{'ok ' if good else 'BAD'} {task['id']:<16} {broken} {base['failed']}/{base['tests']} failed{lost} "
              f"({base['seconds']}s) | fixed {fixed['failed']}/{fixed['tests']} failed ({fixed['seconds']}s)")
        for result in (base, fixed) if not good else (base,):
            for problem in result["problems"]:
                print(f"      {result['label']}: {problem}")
    return usable


if __name__ == "__main__":
    isolate()
    for name in ("work", "grading", "data", "logs"):
        (LAB / name).mkdir(exist_ok=True)
    match sys.argv[1:]:
        case ["validate", *names]:
            sys.exit(not validate(names))
        case ["solution", name, folder]:
            chosen = load(name)
            template(chosen["repo"])
            outcome = run(chosen, Path(folder), f"{name}-{Path(folder).parent.name}")
            print(json.dumps(outcome))
            sys.exit(not outcome["passed"])
        case _:
            sys.exit(__doc__)
