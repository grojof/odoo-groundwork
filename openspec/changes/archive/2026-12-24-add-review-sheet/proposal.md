# Show the reviewer what a person must decide

## Why

`VERIFIED` does not say whether the right people have access. In the benchmark of 2026-12-24, the five runs of
`merge-access` opened a wizard to two more groups. All the tests passed. The AI explained it in its summary, but in one
run it then had to verify again and its last message no longer mentioned it. Whoever only reads the end does not find
out.

## What changes

- `odoo-verify` lists for review, taken from the code and not from what the AI says: who can do what now and could not
  before (and the opposite), the conditions on records that change, each new line that skips the permissions of the
  user, the migration scripts, and the new dependencies.
- `odoo-verify sheet` prints the last result in Markdown, for the pull request.
- The Claude Code plugin shows the review lines to the person when Claude finishes.

## Non-goals

- Judging whether an access right is correct. A person decides it.
- Permissions on views, menus and fields (`groups=`), public routes and raw SQL. They wait for a real case.
