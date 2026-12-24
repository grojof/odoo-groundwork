# Guide for AI agents

- What each part must do: `openspec/specs/`. Work in progress: `openspec/changes/`. A change of behaviour starts there.
- `kit/bin/odoo-verify` is one file, Python 3.10 or later, standard library only.
- Nothing about Odoo is assumed. Read it in the source of 18.0, 19.0 and 20.0, or in the official documentation, and cite it.
- Nothing enters `kit/` until the benchmark or a real failure shows that it is needed.
- When `kit/` changes, raise `version` in `kit/.claude-plugin/plugin.json`: installed plugins only update when it grows.
- Checks: `pytest`, `ruff check .`, `openspec validate --specs`, and with a real Odoo
  `ODOO_BIN="<python> <odoo-bin>" pytest tests/test_with_odoo.py`, for each series.
- `main` only changes with a pull request, merged with squash, after `.github/workflows/checks.yml` passes. The projects
  that call `.github/workflows/verify.yml` use the one in `main`: try a change of it from another repository first.
- `README.md` and `docs/` are for the people who use it, some of them new to Odoo. How it is built or measured goes in
  `openspec/` and `bench/`. When a message, an option or a check changes, change `docs/` and the specs too.
