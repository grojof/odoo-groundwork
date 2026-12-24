# Add the project contract and the verify command

## Why

In the benchmark of 2026-12-24 current models solved 9 or 10 of 10 tasks without help. What still went wrong was
not knowledge of Odoo:

- the AI that could not run Odoo delivered a broken test and said so;
- badly formatted files in 1 to 5 of 10 changes;
- module versions raised in 2 or in 8 of 10 changes, depending on the model;
- the real fix of `mail-greeting` does not reach databases already installed, and nothing said so.

A machine can check all of that. Nobody has to remember it.

## What changes

- **Contract:** `odoo-project.toml`, in the repository of each project: Odoo series, edition, hosting, main branch
  and when module versions change. It holds no paths and no secrets.
- **`odoo-verify`:** one command that checks the contract against the Odoo that is really there, then format,
  module versions, installation, tests, dependent modules and the upgrade of a database with data.
- **Claude Code plugin:** it puts the command within reach and stops Claude once from finishing with modules
  that were not verified.

## Non-goals

- Reviewing design, readability or access rights. That is the review sheet, the next change.
- Installing Odoo or creating workspaces: `odoo_dev_workspace_generator` does it.
- The CI workflow of each project.
