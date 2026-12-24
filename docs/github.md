---
type: how-to
title: "Verify each pull request"
description: "Make GitHub run odoo-verify on every pull request and write in it what a person must decide."
---

# Verify each pull request

GitHub can run `odoo-verify` on each pull request, so nobody depends on somebody else having run it. The pull request
gets a comment with the result and with what a person must decide, and it is updated with each new commit.

## Add it to a project

The project needs its `odoo-project.toml` ([how to create it](getting-started.md#3-prepare-the-project)), with Odoo
Community 18.0, 19.0 or 20.0. Create `.github/workflows/odoo-verify.yml` with this and commit it:

```yaml
name: odoo-verify

on: pull_request

permissions:
  contents: read
  pull-requests: write # for the comment

jobs:
  odoo:
    uses: grojof/odoo-groundwork/.github/workflows/verify.yml@main
```

There is nothing else to configure: the version of Odoo and the folders of the modules come from `odoo-project.toml`. From
then on, a pull request gets a comment like this one:

> ### odoo-verify: VERIFIED
>
> helpdesk_mgmt_merge, compared with `38dca1e683`
>
> **A person must look at this:**
>
> - **visible**: who sees what changes
>   ```text
>   button action_merge in helpdesk_mgmt.ticket_view_form
>     before  Manager (helpdesk_mgmt.group_helpdesk_manager)
>     now     everyone
>   ```
>
> **Checked:** format (3 files); contract (Odoo 18.0 community, server); tests (12 tests in helpdesk_mgmt_merge); …

[Reading the result](results.md) explains each line. A small module takes about three minutes.

## Do not accept what fails

By default GitHub shows the result, but lets anyone merge. To prevent it, in the repository on GitHub open **Settings →
Rules → Rulesets**, create one for the main branch, turn on **Require status checks to pass** and add `odoo / Result`. The
name appears in the list after the first pull request.

## If a module needs others

Those that your modules name in `depends` are installed from the packages of the OCA. For one that is not there, or is
still in a pull request, add a line to `test-requirements.txt`, in the root of the repository. It is the same file that
the OCA uses:

```text
odoo-addon-my_module @ git+https://github.com/my-company/my-repository@18.0#subdirectory=my_module
```

It must be a public repository.

## What is different from your machine

- It uses the [images of the OCA](https://github.com/OCA/oca-ci), with the most recent Odoo of that version. Yours may
  be some weeks older.
- A file without the format of the repository is a failure. On your machine `odoo-verify` corrects it; there, the
  correction would be lost. Run it on your machine and commit what it corrects.
- When a check fails, the complete logs are at the end of the page of that run, in **Artifacts**.
- In a pull request from a fork there is no comment, because GitHub does not let it write. The result is on the page of
  the run.

It does not work yet with Enterprise, nor with modules from private repositories.
