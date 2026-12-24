# Design

- **The images of the OCA** (`ghcr.io/oca/oca-ci`) have Odoo, PostgreSQL's client and the tools that install the add-ons a
  module depends on from the packages of the OCA. The project already states its series in the contract.
- **Dependencies are resolved in a copy** of the repository, because the tools of the OCA write files next to the modules
  and those would count as changes.
- **`odoo-verify` is one file**, so the workflow downloads it from the same commit as the workflow itself.
- **A job for the result.** GitHub takes a skipped job as passed, and the verification is skipped when the contract is
  wrong. The job that a project requires always runs.
- **Two jobs.** The one that runs the code of the pull request can only read. The one that writes the comment runs nothing
  from the pull request, and only exists when the pull request comes from the same repository.
