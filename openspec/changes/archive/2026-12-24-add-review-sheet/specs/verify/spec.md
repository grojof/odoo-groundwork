## ADDED Requirements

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
