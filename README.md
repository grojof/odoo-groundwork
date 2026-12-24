# odoo-groundwork

> Let an AI change your Odoo modules, and know whether the change is safe to accept.

An AI writes Odoo code that looks right. What it does not know is your project: which Odoo it runs on, which other
module it has just broken, or that renaming a field throws away your customers' data. odoo-groundwork is a
**Claude Code plugin** that gives Claude those facts and checks every change against a real Odoo before Claude says
that it has finished.

It is for teams that maintain modules for **Odoo 18.0 or later**, also when not everyone is an Odoo expert.

## What you get

Someone renames a field. The code is correct and all the tests pass, but every customer would lose the values they had
saved. This is what Claude, and you, get to see:

```text
1 module to verify against 38dca1e683: helpdesk_ticket_close_inactive
ok      format      3 files
ok      contract    Odoo 18.0 community, server
ok      versions    version_bump = with-migration
ok      tests       8 tests in helpdesk_ticket_close_inactive
FAIL    upgrade     the data of helpdesk.ticket.team.inactive_tickets_day_limit_warning is lost
                    Move the data in a migration. Only a person may accept the loss, in accepted_loss.
FAILED in 30 s
```

Once the change includes the migration, the last lines say `data kept` and `VERIFIED`.

## How it works

```mermaid
flowchart LR
    You([You ask for<br/>a change]) --> Claude[Claude edits<br/>the modules]
    Claude --> Verify{odoo-verify}
    Verify -- FAIL --> Claude
    Verify -- VERIFIED --> Review([You review<br/>and accept])
    Contract[(odoo-project.toml<br/>what your project runs on)] -.-> Claude
    Contract -.-> Verify
    Odoo[(Your real Odoo)] -.-> Verify
    classDef step fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    classDef check fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef data fill:#ede9fe,stroke:#7c3aed,color:#4c1d95
    class You,Claude,Review step
    class Verify check
    class Contract,Odoo data
```

For each change, `odoo-verify` answers:

- Does it follow the format that your repository sets, such as the OCA's?
- Does it fit the project: the Odoo version, Community or Enterprise, your own server, Odoo.sh or Odoo Online?
- Does it install, and do its tests pass?
- Does it break another module of the repository?
- Can a database that already has data be upgraded without losing any?

It works on temporary databases that it creates and deletes. It never opens yours.

## Quickstart

You need Linux or WSL with Claude Code, Git, PostgreSQL, [uv](https://docs.astral.sh/uv/) and an Odoo that already
starts there.

**1. Install the plugin**, inside Claude Code:

```text
/plugin marketplace add grojof/odoo-groundwork
/plugin install odoo-verify@odoo-groundwork
/reload-plugins
```

**2. Prepare the project.** Open Claude Code in the repository of your modules and say where it runs: `server`,
`odoo.sh` or `online`.

```text
Run odoo-verify init --hosting server and show me the result
```

This creates `odoo-project.toml`. Check that it is right and commit it.

**3. Ask for changes as usual**, in a new session. Claude verifies its work before it finishes and tells you the result.

If something does not start, or you want to use it without Claude Code, see [Getting started](docs/getting-started.md).

## What is still up to you

`VERIFIED` means that the change installs, passes its tests and keeps the data. It does not mean that it does what you
wanted, or that the right people have access. So when Claude finishes, you also see what only a person can decide:

```text
- sudo: 1 new line without the permissions of the user
  helpdesk_mgmt_merge/wizard/helpdesk_ticket_merge.py:87  merged_tickets.sudo().message_ids.filtered(
- access: who can do what changes
  User: Personal tickets (helpdesk_mgmt.group_helpdesk_user_own) can now read, write, create, delete: helpdesk.ticket.merge
```

It comes from the code and the database, not from what the AI says. [Reading the result](docs/results.md) explains each
message.

In a team, GitHub can run the same checks [on each pull request](docs/github.md) and write this in a comment, so that an
expert can review it at a glance.

## Documentation

| I want to… | Read |
|---|---|
| Install it, prepare a project and share it with my team | [Getting started](docs/getting-started.md) |
| Verify each pull request on GitHub | [Verify each pull request](docs/github.md) |
| Know what a message means and what to do | [Reading the result](docs/results.md) |
| Look up a setting or an option | [Reference](docs/odoo-verify.md) |
| See how it was tested with real changes | [Benchmark](bench/README.md) |
| Contribute | [AGENTS.md](AGENTS.md) |

## Status

First version. Tested with Odoo Community 18.0, 19.0 and 20.0, and not yet with Enterprise.

Licensed under [AGPL-3.0](LICENSE) or later.
