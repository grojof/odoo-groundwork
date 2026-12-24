"""odoo-verify against a real Odoo: it must reject each typical mistake and accept the correct change.

    ODOO_BIN="<python> <odoo-bin>" pytest tests/test_with_odoo.py
"""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).parents[1] / "kit/bin/odoo-verify"
pytestmark = pytest.mark.skipif(not os.environ.get("ODOO_BIN"), reason="ODOO_BIN is not set")

MODEL = '''\
from odoo import fields, models


class VerifyLoan(models.Model):
    _name = "verify.loan"
    _description = "Loan"

    name = fields.Char()
    days = fields.Integer(default=7)
    price = fields.Float(default=1.5)
    tag_ids = fields.Many2many("res.partner.category")

    def describe(self):
        return f"{self.name}: {self.days} days"


class VerifyNote(models.Model):
    _name = "verify.note"
    _description = "Note"

    text = fields.Char()
'''
VIEW = """\
<odoo>
    <record id="loan_form" model="ir.ui.view">
        <field name="name">loan form</field>
        <field name="model">verify.loan</field>
        <field name="arch" type="xml">
            <form>
                <group groups="base.group_system"><field name="name"/></group>
            </form>
        </field>
    </record>
    <menuitem id="menu_loan" name="Loans" groups="base.group_system"/>
</odoo>
"""
RECORD = """\
<odoo noupdate="1">
    <record id="first_loan" model="verify.loan">
        <field name="name">Old name</field>
    </record>
</odoo>
"""
TEST = """\
from odoo.tests import TransactionCase


class TestLoan(TransactionCase):
    def test_describe(self):
        self.assertEqual(self.env["verify.loan"].create({"name": "A"}).describe(), "A: 7 days")
"""
LOAN = "verify_a/models/loan.py"
RENAME = [(LOAN, "days = fields", "max_days = fields"), (LOAN, "self.days", "self.max_days")]


def run(command, folder, **kwargs):
    return subprocess.run([str(c) for c in command], cwd=folder, capture_output=True, text=True, **kwargs)


@pytest.fixture(scope="session")
def series():
    done = run([*os.environ["ODOO_BIN"].split(), "--version"], "/")
    return re.search(r"(\d+\.\d+)", done.stdout)[1]


@pytest.fixture
def project(tmp_path, series):
    root = tmp_path / "project"

    def write(name, text):
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def manifest(depends, data):
        return repr({"name": "Test", "version": f"{series}.1.0.0", "license": "AGPL-3", "depends": depends, "data": data})

    write("verify_a/__manifest__.py", manifest(["base"], ["data/loan.xml", "views/loan.xml"]))
    write("verify_a/views/loan.xml", VIEW)
    write("verify_a/__init__.py", "from . import models\n")
    write("verify_a/models/__init__.py", "from . import loan\n")
    write(LOAN, MODEL)
    write("verify_a/data/loan.xml", RECORD)
    write("verify_a/tests/__init__.py", "from . import test_loan\n")
    write("verify_a/tests/test_loan.py", TEST)
    write("verify_b/__manifest__.py", manifest(["verify_a"], ["views/loan.xml"]))
    write("verify_b/views/loan.xml", "<odoo/>\n")
    write("verify_b/__init__.py", "")
    write("verify_b/tests/__init__.py", "from . import test_loan\n")
    write("verify_b/tests/test_loan.py", TEST.replace("TestLoan", "TestDependent"))
    git = ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid"]
    run([*git, "init", "-q", "-b", "main"], root)
    done = run([sys.executable, SCRIPT, "init", "--hosting", "server"], root)
    assert done.returncode == 0, done.stderr
    run([*git, "add", "-A"], root)
    assert run([*git, "commit", "-qm", "base"], root).returncode == 0

    def verify(edits, files=(), *args):
        for name, old, new in edits:
            text = (root / name).read_text(encoding="utf-8")
            assert old in text
            write(name, text.replace(old, new))
        for name, text in dict(files).items():
            write(name, text)
        remote = ["--allow-remote-db"] if os.environ.get("CI") else []  # there PostgreSQL is in another container
        done = run([sys.executable, SCRIPT, *remote, *args], root)
        print(done.stdout, done.stderr)
        assert done.returncode in (0, 1) and "could not be dropped" not in done.stderr
        report = json.loads((root / ".git/odoo-verify/report.json").read_text())
        return {(row["state"], row["check"]): f"{row['text']}\n{row['detail']}" for row in report["checks"]}

    return verify


def migration(series, sql):
    script = f'def migrate(cr, version):\n    cr.execute("""{sql}""")\n'
    return [("verify_a/__manifest__.py", f"{series}.1.0.0", f"{series}.1.1.0")], {
        f"verify_a/migrations/{series}.1.1.0/pre-migration.py": script
    }


def failures(result):
    return {check: text for (state, check), text in result.items() if state == "FAIL"}


def test_a_rename_without_migration_loses_data(project):
    assert "verify.loan.days is lost" in failures(project(RENAME))["upgrade"]


@pytest.mark.parametrize("sql", [
    "ALTER TABLE verify_loan RENAME COLUMN days TO max_days",
    "ALTER TABLE verify_loan ADD COLUMN max_days integer; UPDATE verify_loan SET max_days = days",
])
def test_a_rename_that_moves_the_data_passes(project, series, sql):
    edits, files = migration(series, sql)
    result = project(RENAME + edits, files)
    assert not failures(result)
    assert "data kept" in result["ok", "upgrade"]


def test_a_migration_that_copies_something_else_fails(project, series):
    edits, files = migration(series, "ALTER TABLE verify_loan ADD COLUMN max_days integer; UPDATE verify_loan SET max_days = 7")
    assert "verify.loan.days is lost" in failures(project(RENAME + edits, files))["upgrade"]


def test_what_odoo_converts_or_still_finds_is_kept(project):
    # Odoo converts the column, and the table of a many2many does not depend on the name of the field.
    assert not failures(project([
        (LOAN, "days = fields.Integer(default=7)", 'days = fields.Char(default="7", translate=True)'),
        (LOAN, "tag_ids = ", "label_ids = "),
    ]))


def test_what_no_field_reaches_and_what_is_rounded_is_lost(project):
    lost = failures(project([
        (LOAN, "price = fields.Float(default=1.5)", "price = fields.Integer(default=1)"),
        (LOAN, '    tag_ids = fields.Many2many("res.partner.category")\n', ""),
        (LOAN, MODEL[MODEL.index("\n\nclass VerifyNote"):], ""),
    ]))["upgrade"]
    assert all(f"{name} is lost" in lost for name in ("verify.loan.price", "verify.loan.tag_ids", "verify.note"))


def test_an_accepted_loss_is_shown_for_review(project):
    result = project([(LOAN, '    tag_ids = fields.Many2many("res.partner.category")\n', ""),
                      ("odoo-project.toml", "version_bump", 'accepted_loss = ["verify.loan.tag_ids"]\nversion_bump')])
    assert not failures(result)
    assert "lost on purpose: verify.loan.tag_ids" in result["review", "upgrade"]


def test_a_required_field_without_value_for_old_records_fails(project):
    result = project([(LOAN, "    name = fields.Char()", "    name = fields.Char()\n    code = fields.Char(required=True)"),
                      ("verify_a/data/loan.xml", "Old name</field>", 'Old name</field>\n        <field name="code">X</field>'),
                      ("verify_a/tests/test_loan.py", '"name": "A"', '"name": "A", "code": "X"')])
    assert "upgrade" in failures(result)


def test_a_protected_record_is_listed_for_review(project):
    result = project([("verify_a/data/loan.xml", "Old name", "New name")])
    assert not failures(result)
    assert "verify_a.first_loan (verify.loan): name" in result["review", "upgrade"]


def test_the_dependent_module_that_breaks_is_named(project):
    result = project([(LOAN, "{self.days} days", "{self.days} d"), ("verify_a/tests/test_loan.py", "7 days", "7 d")])
    assert "TestDependent.test_describe" in failures(result)["dependents"]


def test_who_can_do_what_is_shown_for_review(project, series):
    if series >= "20.0":
        name, text = "ir.access.csv", (
            "id,name,model_id,group_id/id,operation,domain\nloan_user,loan,verify.loan,base.group_user,cr,\n"
            "loan_week,loan,verify.loan,base.group_portal,r,\"[('days', '=', 7)]\"\n")
    else:
        name, text = "ir.model.access.csv", (
            "id,name,model_id:id,group_id:id,perm_read,perm_write,perm_create,perm_unlink\n"
            "loan_user,loan,model_verify_loan,base.group_user,1,0,1,0\nloan_partner,loan,model_verify_loan,base.group_portal,1,0,0,0\n")
    files, data = {f"verify_a/security/{name}": text}, f"'data': ['security/{name}', "
    if series < "20.0":
        data += "'security/rule.xml', "
        files["verify_a/security/rule.xml"] = """<odoo><record id="loan_week" model="ir.rule">
            <field name="name">Loans of a week</field><field name="model_id" ref="model_verify_loan"/>
            <field name="groups" eval="[(4, ref('base.group_portal'))]"/>
            <field name="domain_force">[('days', '=', 7)]</field></record></odoo>"""
    result = project([("verify_a/__manifest__.py", "'data': [", data), (LOAN, "{self.name}:", "{self.sudo().name}:")], files)
    assert not failures(result)
    shown = result["review", "access"]
    assert "(base.group_user) can now read, create: verify.loan" in shown
    assert "(base.group_portal) can now read: verify.loan" in shown
    assert "rule verify_a.loan_week is new" in shown and "verify.loan where [('days', '=', 7)]" in shown
    assert "verify.note" not in shown
    assert "verify_a/models/loan.py:14" in result["review", "sudo"]


def test_who_sees_what_is_shown_for_review(project):
    inherits = """<odoo><record id="loan_form" model="ir.ui.view">
        <field name="name">loan form of verify_b</field>
        <field name="model">verify.loan</field><field name="inherit_id" ref="verify_a.loan_form"/>
        <field name="arch" type="xml"><group position="attributes"><attribute name="groups"/></group></field>
    </record></odoo>\n"""
    result = project([
        (LOAN, "price = fields.Float(default=1.5)", 'price = fields.Float(default=1.5, groups="base.group_user")'),
        ("verify_a/views/loan.xml", 'name="Loans" groups="base.group_system"', 'name="Loans"'),
        ("verify_b/views/loan.xml", "<odoo/>\n", inherits),
    ])
    assert not failures(result)
    shown = " ".join(result["review", "visible"].split())
    assert re.search(r"field name in verify_a.loan_form before [^;]*\(base.group_system\) now everyone", shown)
    assert re.search(r"field verify.loan.price before everyone now [^;]*\(base.group_user\)", shown)
    assert re.search(r"menu verify_a.menu_loan before [^;]*\(base.group_system\) now everyone", shown)
    assert "verify.loan.days" not in shown


def test_the_quick_check_runs_the_tests_of_the_change(project):
    result = project([(LOAN, "{self.days} days", "{self.days} d")], (), "--quick")
    assert "TestLoan.test_describe" in failures(result)["tests"]
    assert ("ok", "upgrade") not in result
