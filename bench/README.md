# Benchmark

Does a skill, a command or a rule make an AI write better Odoo code? Nothing enters this repository until it
does so here.

Ten tasks on Odoo 18.0. Nine are real changes from public repositories, stated the way a user would report
them; `rename-field` was written for this benchmark. Each is graded with tests that the solver never sees, on
a throwaway database. A task counts only if it **fails** before the real change and **passes** after it.

| Task | What it exercises |
|---|---|
| `merge-access`, `motive-access` | Access rights of ordinary users |
| `mail-followers`, `partner-reply` | The incoming mail gateway of the core |
| `mail-greeting` | Email templates |
| `inactive-teams` | A scheduled job |
| `equipment-button` | View inheritance, an action, users without access |
| `report-layout` | QWeb report inheritance |
| `brand-account` | Accounting entries |
| `rename-field` | Upgrading a database that holds data |

## Run it

The lab is a disposable Ubuntu 24.04 (`lab/provision.sh`, as root). Inside it:

```bash
python3 bench/grade.py validate                      # every task fails before and passes after
python3 bench/grade.py validate merge-access         # only one
python3 bench/grade.py solution merge-access <folder>  # grade what a solver left in <folder>
```

As root, let an AI solve the tasks and grade the result. Log in once as `solver` first (`claude`):

```bash
python3 bench/solve.py untouched          # no AI: all ten must fail
python3 bench/solve.py bare               # the AI without the Odoo source or a way to run Odoo
python3 bench/solve.py plain --repeat 3   # the AI without our help
python3 bench/solve.py kit --repeat 3     # the AI with a contract and the plugin of kit/
```

`--model` and `--effort` choose the AI. Each run keeps its transcript, its diff and its result in `/opt/lab/results`.

`odoo` grades and sees everything. `solver` is the account the AI works with: it cannot read the history of
the task repositories, the hidden tests or the Windows drives. Grading runs in a private network without
internet, because WSL distributions share one network and a firewall in another one can break the tests.

## Results

2026-12-24. Only the last row has our help: a contract and the plugin of `kit/`.

| AI | Environment | Passed | Cost (USD, API prices) | Changes that needed reformatting |
|---|---|---|---|---|
| Opus 5.6, default effort | repository only | 9/10 | 5.83 | 1 |
| Opus 5.6, default effort | with Odoo source, Odoo and PostgreSQL | 10/10 | 7.40 | 3 |
| Sonnet 5.6, high effort | with Odoo source, Odoo and PostgreSQL | 10/10 | 4.71 | 3 |
| Sonnet 5.6, high effort, two runs | the same, with the plugin | 10/10, 10/10 | 4.70, 4.46 | 0, 0 |

- The one failure is a broken test the AI wrote and could not run. Its button passed the hidden tests.
- Two `rename-field` solutions first failed because the lab lacked `openupgradelib`. They were graded again.
- Reformatting means that `ruff format` or `prettier`, as the repository configures them, changed a file.
- In `merge-access`, all five runs move the messages with `sudo`, as the real fix does. They also open the wizard to the
  groups that only edit their own or their team's tickets. The task says "any helpdesk user who can edit the tickets",
  so that is what it asks for: the statement goes further than the real fix.
- In `mail-greeting` all five wrote a migration. The real fix has none, and its templates are `noupdate`.

What the plugin changed, for Sonnet:
- The hidden tests cannot show an improvement, because it already passed all ten without the plugin.
- Versions raised without a migration went from 6 to 0. The contract states that rule, and without it nobody had told
  the AI.
- All 20 changes ended verified. In 8, the hook stopped a finish with files that had changed after the last check.
- In 7 of those 8, the AI had just undone a `README.rst` that `odoo-verify` had regenerated for no reason. It no longer
  does. The two runs are from before that correction.
- The sessions took 45 and 50 minutes in total, instead of 32.

`odoo-verify` on those 30 changes, with `version_bump = "with-migration"`, and on the ten real fixes:
- It accepts the ten real fixes, and says that the one of `mail-greeting` does not reach installed databases.
- It rejects 7 changes: the broken test, and 6 of Sonnet that raise a version without a migration. The AI had not been
  told that rule.
- It also rejects `rename-field` without its migration, because the data is lost.

## Limits

- These tasks are too easy for current models to show whether a skill helps. Harder ones are needed.

- Ten tasks and one Odoo version show large differences, not small ones.
- Tests measure behaviour. Design, readability and speed with real data still need a reviewer.
- Some of the original changes are older than the models that solve them, so a model may remember them.
