# Guide for AI agents

- What each part must do: `openspec/specs/`. Work in progress: `openspec/changes/`. A change of behaviour starts there.
- `kit/bin/odoo-verify` is one file, Python 3.10 or later, standard library only.
- Nothing about Odoo is assumed. Read it in the source of 18.0, 19.0 and 20.0, or in the official documentation, and cite it.
- Nothing enters `kit/` until the benchmark or a real failure shows that it is needed.
- Checks: `pytest`, `ruff check .`, `openspec validate --specs`, and with a real Odoo
  `ODOO_BIN="<python> <odoo-bin>" pytest tests/test_with_odoo.py`, for each series.
- Keep `docs/odoo-verify.md` and the specs in step with the code.
