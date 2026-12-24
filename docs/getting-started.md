---
type: tutorial
title: "Getting started"
description: "Install odoo-verify, prepare a project, make the first change and share it with the team."
---

# Getting started

## Before you start

Everything runs on the machine where Odoo runs: Linux, or WSL on Windows. If you use WSL, open Claude Code inside WSL
too. You need:

- **Odoo 18.0 or later** that already starts there, with its PostgreSQL on the same machine. Your PostgreSQL user must
  be able to create databases, as Odoo itself needs.
- **Git**, with your modules in a repository.
- **Python 3.10** or later.
- **[uv](https://docs.astral.sh/uv/)**, or `pre-commit`, to check the format.

The format is checked with the `.pre-commit-config.yaml` of your repository. If it has none, that check is skipped and the
result says so. For the format of the OCA, start from
[its template](https://github.com/OCA/oca-addons-repo-template).

## 1. Install the plugin

Inside Claude Code:

```text
/plugin marketplace add grojof/odoo-groundwork
/plugin install odoo-verify@odoo-groundwork
/reload-plugins
```

## 2. Say where your Odoo is

`odoo-verify` finds Odoo by itself in a workspace made with
[odoo_dev_workspace_generator](https://github.com/grojof/odoo_dev_workspace_generator), or when the command `odoo` is
in the `PATH`. Otherwise, add these two lines to `~/.bashrc`, with your own paths, and open Claude Code again from a new
terminal:

```bash
export ODOO_BIN="/path/to/venv/bin/python /path/to/odoo/odoo-bin"
export ODOO_RC="/path/to/odoo.conf"
```

The configuration must have the `addons_path` with your modules and everything they depend on.

## 3. Prepare the project

Open Claude Code in the repository of your modules and ask:

```text
Run odoo-verify init --hosting server and show me the result
```

Choose the word that says where the customer's Odoo runs:

| `--hosting` | When |
|---|---|
| `server` | Your own server or the customer's, with any provider |
| `odoo.sh` | Odoo.sh |
| `online` | Odoo Online, which does not run Python code of your own |

It creates two things, the same for the whole team. Check them and commit them:

- **`odoo-project.toml`**, the contract: what this project runs on.

  ```toml
  odoo = "18.0"
  edition = "community"  # community, enterprise
  hosting = "server"  # server, odoo.sh, online
  branch = "18.0"  # changes are compared with this branch
  version_bump = "with-migration"  # when module versions change: with-migration, always, free
  ```

  Look at `branch` above all: it must be the branch where accepted changes end up. The
  [reference](odoo-verify.md#the-contract) explains each line.
- **A section in `AGENTS.md`**, so that any AI knows that it must verify.

## 4. Make a change

Open a new Claude Code session in the repository and ask for what you need, as a user would tell it:

```text
Helpdesk managers get an access error when they merge two tickets. Fix it.
```

Claude reads the contract, works, and runs `odoo-verify` before it finishes. If it forgets, the plugin reminds it once.
A small module takes less than a minute; one that many others depend on takes several. The first time is slower,
because it installs the dependencies.

When it finishes you see what a person must decide, such as who can do something new. [Read the result](results.md) and
review the change. If you open a pull request, `odoo-verify sheet` prints it for the description, or
[GitHub can write it by itself](github.md).

## 5. Share it with the team

To turn the plugin on for everyone who works in the repository, run this in it and commit `.claude/settings.json`:

```bash
claude plugin marketplace add grojof/odoo-groundwork --scope project
claude plugin install odoo-verify@odoo-groundwork --scope project
```

Each person then runs the same two commands once in their own copy: the file turns the plugin on, but it does not
download it.

So that nothing depends on each person's machine, [make GitHub verify each pull request](github.md) too.

## Update or remove it

```bash
claude plugin marketplace update odoo-groundwork
claude plugin update odoo-verify@odoo-groundwork
claude plugin uninstall odoo-verify@odoo-groundwork
```

Add `--scope project` to the last two if you installed it that way. Before you remove it, `odoo-verify clean` deletes the
temporary databases that it keeps to go faster.

## Without Claude Code

`odoo-verify` is a normal command, for you or for another AI:

```bash
git clone https://github.com/grojof/odoo-groundwork.git ~/odoo-groundwork
mkdir -p ~/.local/bin
ln -s ~/odoo-groundwork/kit/bin/odoo-verify ~/.local/bin/odoo-verify

cd <the repository of your modules>
odoo-verify init --hosting server
odoo-verify
```

Without the plugin nothing reminds the AI to verify. It depends on it reading `AGENTS.md`.

## If it does not start

`CANNOT VERIFY` means that the check could not be made, not that the change is wrong. The next line says why:

| It says | What to do |
|---|---|
| `Odoo not found` | [Say where your Odoo is](#2-say-where-your-odoo-is) |
| `has no odoo-project.toml` | [Prepare the project](#3-prepare-the-project) |
| `has several versions of Odoo` | Add `--series 18.0`, with yours, to `init` |
| `pre-commit is not installed` | `uv tool install pre-commit` |
| `The dependencies cannot be installed, without any change of yours` | Start your Odoo with those modules and solve that first |
| `PostgreSQL is on another machine` | Use a local one. `--allow-remote-db` accepts it, only if that server is for tests |
| `No common commit with …` | Download the main branch: `git fetch origin` |

`odoo-verify where` shows which Odoo, configuration and modules it has found.
