---
type: reference
title: "Reference"
description: "Every setting of odoo-project.toml, every option of odoo-verify, and what it does to the machine."
---

# Reference

## The contract

`odoo-project.toml` is in the repository of the project and is the same for the whole team. It has no paths,
databases or passwords.

```toml
odoo = "18.0"
edition = "community"              # community, enterprise
hosting = "server"                 # server, odoo.sh, online
branch = "18.0"                    # changes are compared with this branch
version_bump = "with-migration"    # when module versions change: with-migration, always, free
```

| Optional | Meaning |
|---|---|
| `modules = ["addons"]` | Folders that hold the modules. By default, the root of the repository |
| `accepted_loss = ["sale.order.old_field"]` | Stored data that this change may lose. A person decides it |

`version_bump`:
- **`with-migration`** is the habit of the OCA: the version only changes with a migration script.
- **`always`** is mandatory on Odoo.sh, which [updates a module by itself only when its version
  grows](https://www.odoo.com/documentation/18.0/administration/odoo_sh/getting_started/branches.html).
- **`free`** leaves it to you. A version that goes down, or a migration that would never run, still fails.

## Where Odoo is

The command uses the first of these:
1. `--odoo "<python> <odoo-bin>"` and `--config <file>`.
2. `ODOO_BIN` and `ODOO_RC`.
3. The workspace of `odoo_dev_workspace_generator` that holds the repository.
4. `odoo` in the `PATH`, as in the images of the OCA.

`odoo-verify where` shows the result, with the path of the exact source.

## What it checks

It looks at the modules that differ from the main branch, committed or not.

| Check | Fails when |
|---|---|
| `format` | The `pre-commit` of the repository fails. What the hooks can correct, they correct |
| `contract` | The installed Odoo is another series or edition, a dependency is missing, a Community project depends on an Enterprise module, or there is Python code for Odoo Online |
| `versions` | The versions do not follow the contract, or a migration script would never run |
| `tests` | A changed module cannot be installed, or its tests fail |
| `dependents` | The tests of a module of the repository that depends on them fail |
| `upgrade` | A database with the previous version cannot be upgraded, or stored data is lost |

The full check also lists what a person must decide: access rights that change, new `sudo()`, migrations and new
dependencies. It compares two databases, one with the previous code and another with the new one: the access rights, with
the groups that include others, and the groups that see each menu, action, view, element of a view and field. [Reading the result](results.md) explains each message.

`format` does not run `oca-gen-addon-readme`, [as the CI of the OCA does not](https://github.com/OCA/oca-addons-repo-template).
There, a bot writes the README after the merge. Without that bot, after you change `readme/` run
`pre-commit run oca-gen-addon-readme --all-files`.

## Commands

| Command | What it does |
|---|---|
| `odoo-verify` | Everything |
| `odoo-verify --quick` | Without `dependents` and `upgrade`. It is for working, not for finishing |
| `odoo-verify init --hosting <where>` | Creates the contract and the section of `AGENTS.md` |
| `odoo-verify where` | Shows which Odoo, configuration and modules it uses |
| `odoo-verify sheet` | Prints the last result in Markdown, for the pull request |
| `odoo-verify clean` | Deletes the databases that it keeps to go faster |

| Option | What it does |
|---|---|
| `--base <revision>` | Compares with that revision instead of the `branch` of the contract |
| `--all` | Checks every module, changed or not |
| `--odoo`, `--config` | Which Odoo and which configuration to use |
| `--series 18.0` | For `init`, when the workspace has several versions of Odoo |
| `--allow-remote-db` | Accepts a PostgreSQL on another machine |
| `--ci` | For [GitHub](github.md) and similar: a file that the hooks correct is a failure, and PostgreSQL can be on another machine |

A module that few others use takes 15 to 60 seconds; one with 22 dependent modules, a little over 2 minutes. The first
time adds the installation of the dependencies.

The exit status is 0 if verified, 1 if the change has a problem, and 2 if it could not be verified. The logs are in
`.git/odoo-verify/logs`.

## What it does to the machine

- It creates databases called `odoo_verify_...` and drops them at the end. It never opens any other.
- It keeps up to six templates with the dependencies, so that the next run is faster. `odoo-verify clean` drops
  them.
- Mail cannot leave: the outgoing server is a closed port. Scheduled jobs do not start.
- It refuses a PostgreSQL on another machine without `--allow-remote-db` or `--ci`.
- It runs the code of the modules and of the `pre-commit` hooks. Do not verify code that you do not trust.

## What it does not prove

- That the change does what was asked, unless its tests say so.
- That access rights are right: it shows which ones change. In views it compares `groups=`, and not conditions such as
  `invisible` or `t-if`.
- That the code is fast with real data.
- That a migration works with the customer's data: the upgrade uses demo data.
- That data moved to another model is safe. It is reported as lost, and a person must look.
