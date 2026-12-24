# odoo-groundwork

Tools for an AI, and for a team that does not know Odoo well, to change Odoo modules safely. For Odoo 18.0 and
later, in the format of the OCA.

Current models already know how to write Odoo code: they solved 9 or 10 of the 10 tasks of our
[benchmark](bench/README.md#results) without help. So this repository does not teach Odoo. It gives the AI the facts of the project and
does not let a change pass until it has been proved against the real Odoo.

| What | Where |
|---|---|
| `odoo-project.toml`, the contract of each project, and the `odoo-verify` command | [docs/odoo-verify.md](docs/odoo-verify.md) |
| Claude Code plugin with both | [`kit/`](kit) |
| Measuring whether something helps | [bench/README.md](bench/README.md) |
| What each part must do, and why | [`openspec/`](openspec) |

## Start

On the Linux or WSL machine that has the project and its Odoo:

```bash
export PATH="$PATH:<this repository>/kit/bin"
cd <the project's repository>
odoo-verify init --hosting server   # or odoo.sh, or online
odoo-verify
```

With Claude Code, `claude --plugin-dir <this repository>/kit` also tells Claude what the project runs on, and asks
it to verify before it finishes.

## Status

Early. The command is tested with Odoo Community 18.0, 19.0 and 20.0. It has not been tried with Enterprise yet.

## Licence

[AGPL-3.0](LICENSE) or later.
