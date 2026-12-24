#!/usr/bin/env python3
"""Let an AI solve the benchmark tasks and grade what it leaves. Runs as root inside the lab host.

    solve.py <arm> [--repeat N] [--model MODEL] [--effort LEVEL] [--jobs N] [task ...]

Arms:
    untouched   nobody touches the code: every task must fail (checks the benchmark itself, no AI)
    bare        the AI with the repository alone: no Odoo source, and nothing to run Odoo with
    plain       the AI with the repository, the Odoo source and a database, and no help from us
    kit         the same, plus the plugin in /opt/lab/kit
"""

import argparse
import contextlib
import json
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import grade

LAB, HERE = grade.LAB, Path(__file__).resolve().parent
RESULTS = LAB / "results"
CLAUDE = "/home/solver/.local/bin/claude"
# Same words for every arm: where things are, never how to work.
PROMPT = """{statement}
The current folder is the repository with the modules, for Odoo 18.0. {machine}
Make the change in the working tree. Do not commit. Nobody will answer questions.
"""
FULL_MACHINE = """This machine has:
- the Odoo 18.0 source in /opt/lab/src/odoo{addons};
- Odoo ready to run as /opt/lab/venv/bin/odoo;
- a local PostgreSQL where you can create and drop databases."""
BARE_MACHINE = "This machine has neither the Odoo source nor a way to run Odoo."
# Where a solver could fetch Odoo from: out of reach while the bare arm runs.
SOURCES = "github.com codeload.github.com raw.githubusercontent.com api.github.com pypi.org files.pythonhosted.org nightly.odoo.com"


def as_user(user, *args, **kwargs):
    return subprocess.run(["runuser", "-u", user, "--", *map(str, args)], capture_output=True, text=True, **kwargs)


CONTRACT = """odoo = "18.0"
edition = "community"
hosting = "server"
branch = "main"
version_bump = "with-migration"
"""


def prepare(task, folder, arm):
    grade.checkout(task, task["base"], folder)
    if arm == "kit":  # what a project that uses the kit already has
        (folder / "odoo-project.toml").write_text(CONTRACT)
        addons = [grade.ODOO / "addons", *(LAB / "src" / name for name in task.get("addons", []))]
        (folder.parent / "odoo.conf").write_text(f"[options]\naddons_path = {','.join(map(str, addons))}\n")
    shutil.chown(folder.parent, "solver", "solver")
    subprocess.run(["chown", "-R", "solver:solver", folder], check=True)
    # A repository without history: the real change must not be in it.
    script = "git init -q -b main && git add -A && git -c user.name=lab -c user.email=lab@localhost commit -qm base"
    done = as_user("solver", "sh", "-c", script, cwd=folder)
    if done.returncode:
        raise RuntimeError(done.stderr)


def clean():
    """Remove what earlier runs left behind: files, databases and sessions could hold a solution."""
    subprocess.run("find /tmp /var/tmp /dev/shm -user solver -delete", shell=True, stderr=subprocess.DEVNULL)
    for path in (".local/share/Odoo", ".cache/odoo-verify", ".claude/projects", ".claude/session-env", ".claude/shell-snapshots"):
        shutil.rmtree(Path("/home/solver") / path, ignore_errors=True)
    owned = "SELECT datname FROM pg_database WHERE pg_get_userbyid(datdba) = 'solver'"
    for name in as_user("solver", "psql", "-X", "-d", "postgres", "-tAc", owned).stdout.split():
        as_user("solver", "dropdb", "--force", name)


@contextlib.contextmanager
def machine(arm):
    """Hide Odoo from the solver while the bare arm runs. Grading uses another account."""
    if arm != "bare":
        yield
        return
    hosts, hidden = Path("/etc/hosts"), [LAB / "src", LAB / "venv"]
    before = hosts.read_text()
    try:
        for path in hidden:
            path.chmod(0o700)
        hosts.write_text(f"{before}\n127.0.0.1 {SOURCES}\n::1 {SOURCES}\n")
        yield
    finally:
        hosts.write_text(before)
        for path in hidden:
            path.chmod(0o755)


def ask(task, folder, arm, model, effort):
    addons = "".join(f"\n- more modules in /opt/lab/src/{name}" for name in task.get("addons", []))
    command = [
        "env", "HOME=/home/solver", "DISABLE_AUTOUPDATER=1",
        *([f"ODOO_BIN={LAB}/venv/bin/odoo", f"ODOO_RC={folder.parent}/odoo.conf"] if arm == "kit" else []), CLAUDE, "-p",
        PROMPT.format(statement=task["statement"].strip(),
                      machine=BARE_MACHINE if arm == "bare" else FULL_MACHINE.format(addons=addons)),
        "--model", model, "--output-format", "stream-json", "--verbose", "--no-session-persistence",
        "--allowedTools", "Read,Edit,Write,Glob,Grep,Bash", "--disallowedTools", "WebFetch,WebSearch",
    ]
    if effort:
        command += ["--effort", effort]
    if arm == "kit":
        command += ["--plugin-dir", LAB / "kit"]
    done = as_user("solver", *command, cwd=folder, timeout=2400)
    events = [json.loads(line) for line in done.stdout.splitlines() if line.startswith("{")]
    final = next((e for e in reversed(events) if e.get("type") == "result"), None)
    if not final or final.get("is_error"):
        raise RuntimeError(f"the AI did not finish: {(final or {}).get('result') or done.stderr[-300:]}")
    usage = final.get("usage", {})
    return done.stdout, {
        "cost_usd": round(final.get("total_cost_usd", 0), 3), "turns": final.get("num_turns"),
        "output_tokens": usage.get("output_tokens"), "minutes": round(final.get("duration_ms", 0) / 60000, 1),
    }


def solve(name, arm, number, model, effort):
    who = "" if arm == "untouched" else f"-{model.removeprefix('claude-')}{f'-{effort}' if effort else ''}"
    task, run = grade.load(name), f"{arm}{who}-{number}"
    folder, kept = LAB / "solve" / run / name / task["repo"], RESULTS / run / name
    row = {"task": name, "arm": arm, "run": number, "model": None if arm == "untouched" else model, "effort": effort}
    try:
        prepare(task, folder, arm)
        transcript = ""
        if arm != "untouched":
            transcript, spent = ask(task, folder, arm, model, effort)
            row |= spent
        done = as_user("odoo", "python3", HERE / "grade.py", "solution", name, folder, timeout=900)
        row |= json.loads(done.stdout.splitlines()[-1]) if done.stdout else {"error": done.stderr[-300:]}
        # Out of the solver's reach, so that no later run can read this one.
        shutil.rmtree(kept, ignore_errors=True)
        kept.mkdir(parents=True)
        (kept / "transcript.jsonl").write_text(transcript)
        (kept / "change.diff").write_text(as_user("solver", "sh", "-c", "git add -AN; git diff", cwd=folder).stdout)
        (kept / "result.json").write_text(json.dumps(row, indent=1))
    except (RuntimeError, subprocess.TimeoutExpired) as error:
        row["error"] = str(error)[:300]  # a broken run is not a failed task: it is reported apart
    finally:
        shutil.rmtree(folder.parent, ignore_errors=True)
    return row


def main():
    parser = argparse.ArgumentParser(usage=__doc__)
    parser.add_argument("arm", choices=["untouched", "bare", "plain", "kit"])
    parser.add_argument("tasks", nargs="*")
    parser.add_argument("--repeat", type=int, default=1)
    parser.add_argument("--model", default="claude-opus-5-6")
    parser.add_argument("--effort", choices=["low", "medium", "high", "xhigh", "max"])
    parser.add_argument("--jobs", type=int, default=6)
    args = parser.parse_args()
    RESULTS.mkdir(mode=0o700, exist_ok=True)
    names = args.tasks or sorted(p.stem for p in grade.TASKS.glob("*.toml"))
    names.sort(key=lambda name: not grade.load(name).get("slow"))
    started, rows = time.monotonic(), []
    # One repetition at a time: two runs of one task never exist together.
    if args.arm == "kit":
        shutil.rmtree(LAB / "kit", ignore_errors=True)
        shutil.copytree(HERE.parent / "kit", LAB / "kit")
        subprocess.run(["chmod", "-R", "a+rX", LAB / "kit"], check=True)
    with machine(args.arm), ThreadPoolExecutor(args.jobs) as pool:
        for number in range(1, args.repeat + 1):
            clean()
            for row in pool.map(lambda name, n=number: solve(name, args.arm, n, args.model, args.effort), names):
                rows.append(row)
                state = "ERROR" if "error" in row else "pass" if row["passed"] else "fail"
                spent = f"${row['cost_usd']} {row['turns']} turns {row['minutes']} min" if "turns" in row else ""
                print(f"{state:<5} {row['task']:<16} run {row['run']} {spent} {row.get('error', '')}", flush=True)
    good = [r for r in rows if "error" not in r]
    print(f"{args.arm}: {sum(r['passed'] for r in good)}/{len(good)} passed, {len(rows) - len(good)} broken runs, "
          f"${sum(r.get('cost_usd', 0) for r in good):.2f}, {time.monotonic() - started:.0f} s")
    return len(good) == len(rows)


if __name__ == "__main__":
    sys.exit(not main())
