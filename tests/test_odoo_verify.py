"""The parts of odoo-verify that need neither Odoo nor PostgreSQL. bench/ exercises the rest."""

import argparse
import importlib.machinery
import importlib.util
import io
import json
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).parents[1] / "kit/bin/odoo-verify"
loader = importlib.machinery.SourceFileLoader("odoo_verify", str(SCRIPT))
ov = importlib.util.module_from_spec(importlib.util.spec_from_loader("odoo_verify", loader))
loader.exec_module(ov)

CONTRACT = {"odoo": "18.0", "edition": "community", "hosting": "server", "branch": "main", "version_bump": "with-migration"}


def write(root, files):
    for name, text in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def contract_text(**changes):
    return "".join(f"{key} = {json.dumps(value)}\n" for key, value in (CONTRACT | changes).items() if value is not None)


def manifest(version="18.0.1.0.0", **more):
    return repr({"name": "x", "version": version, "depends": ["base"], **more})


@pytest.fixture
def repo(tmp_path):
    root = tmp_path / "project"
    write(root, {
        "odoo-project.toml": contract_text(),
        "sale_a/__manifest__.py": manifest(), "sale_a/models/a.py": "A = 1\n", "sale_a/tests/test_a.py": "",
        "sale_b/__manifest__.py": manifest(depends=["sale_a"]),
    })
    git = ["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@example.invalid"]
    for command in (["init", "-q", "-b", "main"], ["add", "-A"], ["commit", "-qm", "base"]):
        subprocess.run([*git, *command], check=True)
    return root


def change_of(root, **contract):
    contract = ov.OPTIONAL | CONTRACT | contract
    return ov.Change(root, contract, ov.base_commit(root, contract))


def states(check, *args):
    report = ov.Report()
    check(*args, report)
    return [(row["state"], row["text"]) for row in report.rows]


# --- contract


@pytest.mark.parametrize("changes, said", [
    ({"hosting": "odoosh"}, "hosting is 'odoosh'; it must be one of: server, odoo.sh, online"),
    ({"edition": None}, "missing: edition"),
    ({"databse": "x"}, "unknown key: databse"),
    ({"hosting": "odoo.sh"}, "version_bump must be"),
])
def test_a_wrong_contract_says_what_is_wrong(tmp_path, changes, said):
    write(tmp_path, {"odoo-project.toml": contract_text(**changes)})
    with pytest.raises(ov.Stop, match=said.replace(".", r"\.")):
        ov.load_contract(tmp_path)


def fake_host(series="18.0"):
    return argparse.Namespace(series=series, core=Path("/odoo/odoo"))


def test_the_contract_is_compared_with_the_real_odoo(repo):
    write(repo, {"sale_a/models/a.py": "A = 2\n"})
    change = change_of(repo)
    modules = change.modules | {"base": (repo, {}), "web_enterprise": (repo, {"license": "OEEL-1"})}
    contract = ov.OPTIONAL | CONTRACT
    assert states(ov.check_contract, contract, fake_host(), change, modules)[0][0] == "ok"
    assert "this is 19.0" in states(ov.check_contract, contract, fake_host("19.0"), change, modules)[0][1]
    online = states(ov.check_contract, contract | {"hosting": "online"}, fake_host(), change, modules)
    assert online == [("FAIL", "sale_a has Python code, and Odoo Online does not run it")]
    modules["sale_a"][1]["depends"] = ["web_enterprise"]
    assert "is an Enterprise module" in states(ov.check_contract, contract, fake_host(), change, modules)[0][1]
    modules["sale_a"][1]["depends"] = ["nowhere"]
    assert "sale_a depends on nowhere" in states(ov.check_contract, contract, fake_host(), change, modules)[0][1]


# --- finding Odoo


def test_odoo_is_found_in_the_workspace_that_holds_the_repository(repo, monkeypatch):
    for name in ("ODOO_BIN", "ODOO_RC"):
        monkeypatch.delenv(name, raising=False)
    top, source = repo.parent, repo.parent / ".repos/odoo-18.0"
    write(top, {
        "workspace.json": "{}", ".venv/odoo18/bin/python": "", ".repos/odoo-18.0/odoo-bin": "",
        "config/odoo18.conf": f"[options]\nhttp_port = 8069\naddons_path = {repo},{source}/addons\n",
    })
    command, config = ov.find_odoo(repo, "18.0")
    assert command == [top / ".venv/odoo18/bin/python", source / "odoo-bin"]
    assert config == top / "config/odoo18.conf"
    assert ov.find_odoo(repo)[0] == command  # init does not know the series yet
    write(top, {"config/odoo19.conf": "[options]\n"})
    with pytest.raises(ov.Stop, match="several versions"):
        ov.find_odoo(repo)
    write(top, {"venv/bin/python": "", "venv/bin/odoo": "#!/usr/bin/python3\n"})
    monkeypatch.setenv("ODOO_BIN", str(top / "venv/bin/odoo"))  # what the person says comes first
    assert ov.find_odoo(repo, "18.0") == ([(top / "venv/bin/python").resolve(), top / "venv/bin/odoo"], None)


# --- what changed


def test_changes_are_found_whether_git_knows_them_or_not(repo):
    assert change_of(repo).names == []
    write(repo, {"sale_a/README.rst": "x", "notes.txt": "x"})
    assert change_of(repo).names == []
    write(repo, {"sale_b/models/new.py": "B = 1\n", "sale_a/tests/test_a.py": "x = 1\n"})
    assert change_of(repo).names == ["sale_a", "sale_b"]


def test_a_removed_module_is_reported(repo):
    (repo / "sale_b/__manifest__.py").unlink()
    change = change_of(repo)
    assert change.names == [] and change.removed == ["sale_b"]


def test_the_state_of_the_files_does_not_touch_the_index(repo):
    clean = ov.tree_id(repo)
    write(repo, {"sale_a/new.py": ""})
    dirty = ov.tree_id(repo)
    assert dirty != clean
    status = subprocess.run(["git", "-C", str(repo), "status", "--short"], capture_output=True, text=True).stdout
    assert status == "?? sale_a/new.py\n"
    (repo / "sale_a/new.py").unlink()
    assert ov.tree_id(repo) == clean


def test_when_pre_commit_cannot_run_it_says_why(repo, tmp_path, monkeypatch):
    write(repo, {".pre-commit-config.yaml": "repos: []\n", "sale_a/models/a.py": "A = 2\n"})
    write(tmp_path, {"bin/pre-commit": "#!/bin/sh\necho 'An error has occurred: no node'\nexit 3\n"})
    (tmp_path / "bin/pre-commit").chmod(0o755)
    monkeypatch.setenv("PATH", f"{tmp_path}/bin", prepend=":")
    report = ov.Report()
    ov.check_format(change_of(repo), report)
    assert report.rows[0]["text"] == "pre-commit cannot run" and "no node" in report.rows[0]["detail"]


def test_what_python_writes_next_to_the_code_is_not_a_change(repo):
    files, tree = ov.changed_files(repo, "HEAD"), ov.tree_id(repo)
    write(repo, {"sale_a/__pycache__/x.pyc": "1", "sale_a/models/__pycache__/x.pyc": "1", "__pycache__/x.pyc": "1"})
    assert ov.changed_files(repo, "HEAD") == files and ov.tree_id(repo) == tree
    write(repo, {"sale_a/models/new.py": "A = 1\n"})
    assert ov.changed_files(repo, "HEAD") != files and ov.tree_id(repo) != tree


# --- format


@pytest.mark.parametrize("ci, result", [(False, "ok"), (True, "FAIL")])
def test_in_ci_a_file_that_the_hooks_correct_is_a_failure(repo, tmp_path, monkeypatch, ci, result):
    write(repo, {".pre-commit-config.yaml": "repos: []\n", "sale_a/models/a.py": "A=2\n"})
    write(tmp_path, {"bin/pre-commit": f"#!/bin/sh\necho 'A = 2' > '{repo}/sale_a/models/a.py'\n"})
    (tmp_path / "bin/pre-commit").chmod(0o755)
    monkeypatch.setenv("PATH", f"{tmp_path}/bin", prepend=":")
    report = ov.Report()
    ov.check_format(change_of(repo), report, ci)
    assert report.rows[0]["state"] == result and "sale_a/models/a.py" in report.rows[0]["detail"]


def test_the_readme_generator_is_skipped_as_in_the_ci_of_the_oca(repo, tmp_path, monkeypatch):
    write(repo, {".pre-commit-config.yaml": "repos: []\n", "sale_a/models/a.py": "A = 2\n"})
    write(tmp_path, {"bin/pre-commit": f'#!/bin/sh\necho "$SKIP" > "{tmp_path}/skipped"\n'})
    (tmp_path / "bin/pre-commit").chmod(0o755)
    monkeypatch.setenv("PATH", f"{tmp_path}/bin", prepend=":")
    monkeypatch.setenv("SKIP", "mine")
    assert [state for state, _ in states(ov.check_format, change_of(repo))] == ["ok"]
    assert (tmp_path / "skipped").read_text().strip() == "mine,oca-gen-addon-readme"


# --- versions


@pytest.mark.parametrize("policy, version, script, result", [
    ("with-migration", "18.0.1.0.0", None, "ok"),
    ("with-migration", "18.0.1.1.0", None, "leave the version"),
    ("with-migration", "18.0.1.1.0", "18.0.1.1.0", "ok"),
    ("with-migration", "18.0.1.1.0", "1.1.0", "ok"),
    ("with-migration", "18.0.1.0.0", "18.0.2.0.0", "never runs"),
    ("with-migration", "18.0.2.0.0", "18.0.1.0.0", "never runs"),
    ("always", "18.0.1.0.0", None, "raise its version"),
    ("always", "18.0.1.0.1", None, "ok"),
    ("free", "18.0.1.0.1", None, "ok"),
    ("free", "18.0.0.9.0", None, "goes down"),
])
def test_versions_follow_the_policy_and_migrations_run(repo, policy, version, script, result):
    write(repo, {"sale_a/models/a.py": "A = 2\n", "sale_a/__manifest__.py": manifest(version)})
    if script:
        write(repo, {f"sale_a/migrations/{script}/pre-migration.py": ""})
    contract = ov.OPTIONAL | CONTRACT | {"version_bump": policy}
    state, text = states(ov.check_versions, contract, change_of(repo))[0]
    assert (state == "ok") if result == "ok" else (state == "FAIL" and result in text)


# --- reading Odoo's log


def test_the_log_gives_the_failure_with_its_traceback(tmp_path):
    path = tmp_path / "tests.log"
    path.write_text("""\
2026-12-24 13:01:37,297 7455 INFO db odoo.tests.stats: sale_a: 4 tests 1.28s 34 queries
2026-12-24 13:01:37,297 7455 WARNING db odoo.fields: careful
2026-12-24 13:01:37,298 7455 ERROR db odoo.addons.sale_a.tests.test_a: ERROR: TestA.test_x
Traceback (most recent call last):
  File "x.py", line 1, in test_x
ValueError: boom
2026-12-24 13:01:38,000 7455 ERROR db odoo.modules.loading: Module sale_a: 0 failures, 1 errors of 2 tests
2026-12-24 13:01:38,001 7455 ERROR db odoo.tests.result: 0 failed, 1 error(s) of 2 tests when loading database 'db'
""")
    log = ov.Log(path, 1)
    assert (log.failed, log.tests, log.tested, log.warnings) == (True, 2, {"sale_a"}, ["careful"])
    assert len(log.problems) == 1 and "ValueError: boom" in log.summary()
    path.write_text("Killed\n")
    assert "Odoo ended with status 137" in ov.Log(path, 137).summary()


def test_only_records_left_as_they_were_are_stale():
    fresh = {"m.a": ("mail.template", {"body": "new", "name": "A"}), "m.b": ("mail.template", {"body": "new"})}
    fresh["m.c"] = ("ir.cron", {})
    before = {"m.a": ("mail.template", {"body": "old", "name": "A"}), "m.b": ("mail.template", {"body": "old"})}
    after = {"m.a": ("mail.template", {"body": "old", "name": "A"}), "m.b": ("mail.template", {"body": "migrated"})}
    assert ov.stale_records(fresh, before, after) == ["m.a (mail.template): body", "m.c (ir.cron) is missing"]


# --- what a person must decide


def rights(can, includes=None, conditions=None, names="abc"):
    can = {pair: set(operations) for pair, operations in can.items()}
    return ov.Rights({"wizard", "ticket"}, {g: g.upper() for g in names}, includes or {}, can, conditions)


def test_a_right_is_shown_once_for_the_group_that_gains_it():
    includes = {"b": {"a"}, "c": {"b"}}  # c includes b, which includes a
    before = rights({("wizard", "c"): "crud", ("ticket", "a"): "r"}, includes)
    after = rights({("wizard", "a"): "crud", ("ticket", "a"): "r"}, includes)
    assert ov.access_changes(before, after) == ["A (a) can now read, write, create, delete: wizard"]
    assert ov.access_changes(after, before) == ["A (a) can no longer read, write, create, delete: wizard"]
    assert ov.access_changes(before, before) == []


def test_rights_for_everyone_and_through_a_group_are_not_missed():
    before, after = rights({("wizard", "a"): "r"}), rights({("wizard", "a"): "r", ("ticket", "everyone"): "ru"})
    assert ov.access_changes(before, after) == ["everyone can now read, write: ticket"]
    after = rights({("wizard", "a"): "r"}, {"b": {"a"}})
    assert ov.access_changes(before, after) == ["B (b) now includes A (a)"]
    after = rights({("wizard", "a"): "r"}, {"n": {"a"}}, names="abcn")
    assert ov.access_changes(before, after) == ["N (n) now includes A (a)"]


def test_conditions_show_what_they_were():
    was, now = (("ticket", ("a",), frozenset("ru"), f"[('user_id', '=', {who})]") for who in ("user.id", "False"))
    before, after = rights({}, conditions={"m.own": was}), rights({}, conditions={"m.own": now})
    assert ov.access_changes(before, after) == [
        "rule m.own changes", "  before  A (a): read, write ticket where [('user_id', '=', user.id)]",
        "  now     A (a): read, write ticket where [('user_id', '=', False)]",
    ]
    assert ov.access_changes(before, rights({}))[0] == "rule m.own disappears"


def test_what_existed_and_other_people_see_now():
    before = {"button merge in m.form": [["m.boss", "!m.guest"]], "menu m.a": [[]], "field t.cost": [["m.boss,m.user"]],
              "field t.gone": [["m.boss"]], "field t.name": [[], ["m.boss"]]}
    after = {"button merge in m.form": [[]], "menu m.a": [["m.boss"]], "field t.cost": [["m.boss,m.user"]],
             "field t.new": [["m.boss"]], "field t.name": [["m.boss"], [], []]}
    assert ov.visibility_changes(before, after, {"m.boss": "Boss"}) == [
        "button merge in m.form", "  before  Boss (m.boss) and also not m.guest", "  now     everyone",
        "menu m.a", "  before  everyone", "  now     Boss (m.boss)",
    ]


def test_only_new_lines_without_permissions_are_listed():
    old = "a = self.sudo().a\nb = self.b\n"
    new = ("b = self.b.sudo(False)\n# never .sudo() here\n    a = self.sudo().a\n"
           "c = x.with_user(SUPERUSER_ID).c\nd = self.sudo().a\n")
    assert ov.new_elevated_lines(old, new) == [(4, "c = x.with_user(SUPERUSER_ID).c"), (5, "d = self.sudo().a")]


def test_new_dependencies_migrations_and_sudo_are_for_a_person(repo):
    write(repo, {
        "sale_a/__manifest__.py": manifest(depends=["base", "mail"], external_dependencies={"python": ["requests"]}),
        "sale_a/models/a.py": "A = self.sudo()\n", "sale_a/tests/test_a.py": "B = self.sudo()\n",
        "sale_a/migrations/18.0.1.0.1/post-migration.py": "",
    })
    report = ov.Report()
    ov.check_decisions(change_of(repo), report)
    assert {row["state"] for row in report.rows} == {"review"}
    shown = {row["check"]: row["text"] + row["detail"] for row in report.rows}
    assert "sale_a/models/a.py:1  A = self.sudo()" in shown["sudo"] and "test_a" not in shown["sudo"]
    assert "sale_a/migrations/18.0.1.0.1/post-migration.py" in shown["migration"]
    assert shown["depends"] == "sale_a now needs mail, requests (Python library)"


def test_the_sheet_is_only_for_the_files_that_were_verified(repo, capsys, monkeypatch):
    monkeypatch.chdir(repo)
    write(repo, {"sale_a/models/a.py": "A = 2\n"})
    with pytest.raises(ov.Stop, match="Run odoo-verify first"):
        ov.sheet(None)
    rows = [{"state": "ok", "check": "tests", "text": "2 tests", "detail": ""},
            {"state": "review", "check": "access", "text": "who can do what changes", "detail": "A can now read x"}]
    result = {"passed": True, "full": True, "tree": ov.tree_id(repo), "base": "a" * 40, "modules": ["sale_a"], "checks": rows}
    (ov.state_folder(repo) / "report.json").write_text(json.dumps(result))
    ov.sheet(None)
    text = capsys.readouterr().out
    assert "VERIFIED" in text and "- **access**: who can do what changes\n  ```text\n  A can now read x\n  ```" in text
    said = finish(monkeypatch, capsys, repo)
    assert "decision" not in said and "- access: who can do what changes\n  A can now read x" in said["systemMessage"]
    assert "```" not in said["systemMessage"]
    assert finish(monkeypatch, capsys, repo) is None  # only once
    write(repo, {"sale_a/models/a.py": "A = 3\n"})
    with pytest.raises(ov.Stop):
        ov.sheet(None)


# --- finishing without verifying


def finish(monkeypatch, capsys, root, **event):
    monkeypatch.setattr("sys.stdin", io.StringIO(json.dumps({"cwd": str(root), "hook_event_name": "Stop", **event})))
    assert ov.hook(argparse.Namespace(odoo=None, config=None)) == 0
    said = capsys.readouterr().out
    return json.loads(said) if said else None


def test_claude_is_asked_once_to_verify(repo, monkeypatch, capsys):
    assert finish(monkeypatch, capsys, repo) is None  # nothing changed
    write(repo, {"sale_a/models/a.py": "A = 2\n"})
    assert finish(monkeypatch, capsys, repo.parent)["decision"] == "block"  # also from the folder above
    assert "Not verified" in finish(monkeypatch, capsys, repo)["systemMessage"]  # once for each state
    write(repo, {"sale_a/models/a.py": "A = 3\n"})
    assert "Not verified" in finish(monkeypatch, capsys, repo, stop_hook_active=True)["systemMessage"]
    assert finish(monkeypatch, capsys, repo)["decision"] == "block"
    report = {"passed": True, "full": True, "tree": ov.tree_id(repo)}
    path = ov.state_folder(repo) / "report.json"
    path.write_text(json.dumps(report | {"full": False}))
    assert finish(monkeypatch, capsys, repo) is not None  # the quick check is not enough
    path.write_text(json.dumps(report))
    assert finish(monkeypatch, capsys, repo) is None
    write(repo, {"sale_a/models/a.py": "A = 4\n"})
    assert finish(monkeypatch, capsys, repo)["decision"] == "block"


def test_projects_without_contract_are_left_alone(repo, monkeypatch, capsys):
    (repo / "odoo-project.toml").unlink()
    write(repo, {"sale_a/models/a.py": "A = 2\n"})
    assert finish(monkeypatch, capsys, repo) is None
