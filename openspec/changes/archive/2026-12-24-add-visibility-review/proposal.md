# Show who sees something new

## Why

The review sheet shows who may read or write a model, but not who sees a button, a menu or a field. `groups=` decides
that, and a change can remove it without any test failing.

## What changes

The full check compares, before and after the change, the groups of menus, actions, views, the elements inside the views
and the fields of the models. It lists for review what already existed and is now for other people.

## Non-goals

- New buttons, menus or fields: whoever reviews them already sees them in the change.
- Conditions such as `invisible` or `t-if`, which depend on the data.
