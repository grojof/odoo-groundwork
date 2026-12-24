# github-check Specification

## Purpose

Verify each pull request of a project on GitHub, so that the team does not depend on each person running `odoo-verify`,
and show in it what a person must decide.

## Requirements

### Requirement: The contract decides where it runs

The workflow SHALL take the Odoo series from the contract of the project, and SHALL stop with an explanation when the
contract is missing or asks for an edition that it does not support.

#### Scenario: Enterprise project

- **WHEN** the contract says `edition = "enterprise"`
- **THEN** the workflow fails and says that it does not support it yet

### Requirement: The result is in the pull request

The workflow SHALL fail when the change is not verified, and SHALL keep one comment with the review sheet in the pull
request, updated on each run.

#### Scenario: Second commit

- **WHEN** a commit is added to a pull request that already has the comment
- **THEN** the comment is updated and there is still only one

### Requirement: One check to require

The workflow SHALL have a job that passes only when the change was verified, for the project to require it before merging.

#### Scenario: The contract is wrong

- **WHEN** the contract cannot be read, and so nothing is verified
- **THEN** that job fails

### Requirement: The code under review cannot write

The job that runs the code of the pull request SHALL only have permission to read.

#### Scenario: Pull request from a fork

- **WHEN** the pull request comes from another repository
- **THEN** the change is verified and no comment is written
