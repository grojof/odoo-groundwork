## ADDED Requirements

### Requirement: What is verified

The command SHALL verify the modules that differ from the main branch, committed or not.

#### Scenario: New file not added to Git

- **WHEN** a module has a new file that Git does not track yet
- **THEN** the module counts as changed

### Requirement: Format

The command SHALL run the repository's own `pre-commit` configuration on the changed files, and SHALL keep the
corrections it makes.

#### Scenario: Only formatting was wrong

- **WHEN** the hooks correct the files and then pass
- **THEN** the check passes and names the corrected files

#### Scenario: Generated README

- **WHEN** a change does not touch the README of a module whose generated README is out of date
- **THEN** the command leaves `README.rst` and `static/description/index.html` as they were

### Requirement: Module versions

The command SHALL apply the version policy of the contract, and SHALL fail when a migration script would not run.

#### Scenario: Script that never runs

- **WHEN** a change adds `migrations/18.0.2.0.0` and the module version is 18.0.1.0.0
- **THEN** the check fails

### Requirement: Installation and tests

The command SHALL install the changed modules in a new database and run their tests, and then those of the modules
of the repository that depend on them.

#### Scenario: A dependent module breaks

- **WHEN** a change passes its own tests and breaks those of a module that depends on it
- **THEN** the check fails and names that test

#### Scenario: Module without tests

- **WHEN** a changed module runs no tests
- **THEN** the result says so

### Requirement: Upgrade with data

The command SHALL upgrade a database installed with the main branch, and SHALL fail when stored data is lost
without being listed in `accepted_loss`.

#### Scenario: Renamed field without migration

- **WHEN** a change renames a stored field and has no migration
- **THEN** the check fails and names the field

#### Scenario: Renamed field with migration

- **WHEN** the migration renames the column or copies its values
- **THEN** the check passes

#### Scenario: Protected record

- **WHEN** a change edits a `noupdate` record and an upgraded database keeps the old value
- **THEN** the result lists the record for review

### Requirement: Other databases are untouched

The command SHALL only create and drop databases with its own prefix, and SHALL refuse a remote PostgreSQL unless it
is explicitly allowed.

#### Scenario: Remote server

- **WHEN** the configuration points to another host
- **THEN** the command stops before connecting

### Requirement: Finishing unverified

The plugin SHALL stop Claude once from finishing while the changed modules have not passed the full verification
in their current state.

#### Scenario: Files edited after verifying

- **WHEN** Claude edits a module after a successful verification and tries to finish
- **THEN** it is told to verify again
