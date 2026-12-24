## ADDED Requirements

### Requirement: Who sees what

The full check SHALL list for review the menus, actions, views, elements of views and fields that existed before the
change and whose groups are different after it, with the groups before and after.

#### Scenario: An inheriting view opens a field to everyone

- **WHEN** a change removes, from another view, the groups of a field that only some people saw
- **THEN** the result names the field, the view, who saw it before and who sees it now
