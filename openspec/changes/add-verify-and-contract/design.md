# Design

## The contract says what, the machine says where

The contract is shared by the team, so it only holds facts about the project. Where Odoo is comes from the
machine: `--odoo` and `--config`, then `ODOO_BIN` and `ODOO_RC` (Odoo's own variable), then the workspace of
`odoo_dev_workspace_generator` that contains the repository, then `odoo` in the `PATH`, as in the OCA images.
Odoo itself is then asked for its series and add-ons path. A contract that does not match is an error.

## Databases

- `verify` only creates databases with its own prefix, and only drops those. It never opens another one.
- It writes its own configuration, with the connection and the add-ons path of the original. Workers, filters
  and mail servers are not inherited, and mail goes to a closed port.
- It refuses a PostgreSQL that is not on this machine unless `--allow-remote-db` is given (CI services).
- The dependencies are installed once in a template, keyed by their files, and cloned for every run.

## Proving that an upgrade keeps the data

The old code is installed, the columns that the new code no longer has are filled with recognisable values, and
the database is upgraded. A column is kept if a migration gave it another name (same `attnum` in PostgreSQL), if
Odoo converted its values to another type without changing them, or if they are in another column of the table.
Otherwise it is lost, and the change fails unless the contract lists it in `accepted_loss`, where the reviewer sees
it.

What counts is that a field reaches the data. Odoo 18.0 to 20.0 leave the table of a removed many2many or model in
the database (`_drop_column` and `_drop_table` in `ir_model.py`), but nobody sees it again.

- **Rejected: comparing with a fresh installation only.** A lost column and a renamed one look the same.
- **Rejected: requiring a migration script.** Its presence does not prove that it runs or that it works.

## `noupdate` records

Odoo does not rewrite them on upgrade. When a change edits one and an upgraded database keeps the old value, it
is reported for review, not as a failure: keeping what the customer customised is often right.

## Version changes

- Odoo.sh updates a module by itself only when its version grows
  (`content/administration/odoo_sh/getting_started/branches.rst`, 18.0), so there it is mandatory.
- Elsewhere the default is the OCA habit: only with a migration script.
- A script newer than the version of its module never runs. That always fails.

## Differences between series

- From 19.0 demo data must be asked for (`--with-demo`), and `-i` does not run the tests of a module that is
  already installed. Modules are therefore installed with `--skip-auto-install`, as the OCA images do.

## Stopping an unverified finish

Claude Code runs the hook when Claude is about to finish. It blocks once for each state of the files, so it cannot
loop, and a person who asks a question with work half done is not trapped. Other tools read `AGENTS.md`.
