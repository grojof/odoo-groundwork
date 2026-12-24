# verify Specification

## Purpose

Prove a change to Odoo modules against the project's contract and the real Odoo before it is called finished.

## Requirements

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

### Requirement: Decisions for a person

The full check SHALL list for review, from the code and the databases and not from what the author says: the access
rights that groups gain or lose, the conditions on records that change, the new lines that skip the permissions of the
user, the changed migration scripts and the new dependencies. None of them makes the check fail.

#### Scenario: A wizard is opened to more users

- **WHEN** a change gives access to a group that did not have it, and other groups include that group
- **THEN** the result names the group, the model and the operations, and does not repeat it for the others

#### Scenario: Code that was only moved

- **WHEN** a line with `sudo()` already existed in the file
- **THEN** it is not listed

### Requirement: Review sheet

The command `sheet` SHALL print the last full result in Markdown, and SHALL refuse when the files have changed since.

#### Scenario: Files changed after the check

- **WHEN** a file changes after the last verification
- **THEN** the command asks to verify again

### Requirement: The person sees the review lines

When Claude finishes with a verified change, the plugin SHALL show the review lines to the person, once for each state
of the files.

#### Scenario: The summary of the AI does not mention them

- **WHEN** Claude finishes and the last result has review lines
- **THEN** the person sees them without asking

### Requirement: Who sees what

The full check SHALL list for review the menus, actions, views, elements of views and fields that existed before the
change and whose groups are different after it, with the groups before and after.

#### Scenario: An inheriting view opens a field to everyone

- **WHEN** a change removes, from another view, the groups of a field that only some people saw
- **THEN** the result names the field, the view, who saw it before and who sees it now

### Requirement: Continuous integration

With `--ci` the command SHALL fail when a hook corrects a file, because the correction is not in what was committed, and
SHALL accept a PostgreSQL on another machine.

#### Scenario: Badly formatted file in a pull request

- **WHEN** a hook corrects a committed file
- **THEN** the check fails and names the file
