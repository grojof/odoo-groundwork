# Design

- **Menus, actions and views** keep their groups in tables that have the same names in 18.0, 19.0 and 20.0, so SQL is
  enough.
- **Elements of a view** are compared in the combined view, which Odoo itself builds with `_get_combined_arch`, because an
  inheriting view can change the groups of another one. An element also depends on the groups of those that contain it,
  as in `_postprocess_view`.
- **Fields** take `groups` from Python (`Field.groups`), and `ir.model.fields` does not have it in 18.0 and 19.0 ("CLEANME
  unimplemented field"). Only a loaded Odoo knows it.
- The last two need `odoo shell` in each database, some seconds. It only runs when a view changes or a changed Python file
  mentions `groups=`.
