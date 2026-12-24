# Verify each pull request on GitHub

## Why

On the machine of each person, `odoo-verify` depends on someone running it. In a team, the reviewer needs to know that it
has passed on exactly what is in the pull request, and to see what a person must decide without downloading anything.

## What changes

- A reusable workflow that a project calls with a few lines. It reads the contract, uses the image of the OCA for that Odoo
  series, installs the dependencies, runs `odoo-verify` and writes the review sheet in the pull request.
- `odoo-verify --ci`: the committed files are what counts, so a file that the hooks correct is a failure.
- The checks of this repository run on GitHub too, with the same images.

## Non-goals

- Enterprise: its code is private and needs a key. The workflow says so and stops.
- Deploying.
