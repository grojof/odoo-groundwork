# project-contract Specification

## Purpose

State what a project runs on, once, for the whole team and any AI.

## Requirements

### Requirement: One contract per project

A project SHALL state its Odoo series, edition, hosting, main branch and version policy in `odoo-project.toml`,
at the root of its repository. An unknown key, a missing key or an unknown value SHALL be an error.

#### Scenario: A misspelt value

- **WHEN** the contract says `hosting = "odoosh"`
- **THEN** the command names the key and the values it accepts, and does not go on

### Requirement: The contract matches reality

The command SHALL ask the installed Odoo for its series and its modules, and SHALL fail when they contradict the
contract.

#### Scenario: Another series

- **WHEN** the contract says `18.0` and the Odoo found is 19.0
- **THEN** the check fails and names both

#### Scenario: Enterprise dependency in a Community project

- **WHEN** a changed module depends, directly or not, on a module with the Enterprise licence
- **THEN** the check fails and names that module

#### Scenario: Python for Odoo Online

- **WHEN** the hosting is `online` and a changed module has Python code
- **THEN** the check fails, because Odoo Online does not run it

### Requirement: Creating the contract

`init` SHALL take the series and the edition from the Odoo it finds, and SHALL ask for the hosting, which it
cannot find out. It SHALL NOT overwrite a contract.

#### Scenario: Hosting not given

- **WHEN** `init` runs without `--hosting`
- **THEN** it writes nothing and says what is missing
