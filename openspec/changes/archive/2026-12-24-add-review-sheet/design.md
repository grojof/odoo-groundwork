# Design

## Access rights are compared in the database, not in the files

`verify` already has a database with the previous code and another with the new one. Comparing them gives the result of
CSV, XML and Python together, and with the inheritance between groups: when a group gains a right, the groups that
include it gain it too, and only the first one is shown.

- **Until 19.0**, `ir.model.access` says what a group may do and `ir.rule` on which records
  (`_get_allowed_models` in `ir_model.py`, `_get_rules` in `ir_rule.py`). An access without a group is for everyone.
- **In 20.0** both are `ir.access`: with a group it is a permission, and without one, a restriction
  (`_compute_kind` in `ir_access.py`).
- **Rejected: showing the diff of `security/`.** It does not say who is affected, and it misses what XML or Python do.

## The person sees it without the AI in between

The `Stop` hook answers with `systemMessage`, which Claude Code shows to the user, once for each state of the files.
