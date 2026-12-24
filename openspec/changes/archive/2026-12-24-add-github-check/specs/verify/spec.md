## ADDED Requirements

### Requirement: Continuous integration

With `--ci` the command SHALL fail when a hook corrects a file, because the correction is not in what was committed, and
SHALL accept a PostgreSQL on another machine.

#### Scenario: Badly formatted file in a pull request

- **WHEN** a hook corrects a committed file
- **THEN** the check fails and names the file
