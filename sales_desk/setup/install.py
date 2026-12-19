"""Install and uninstall steps: the stock Selling workspace per role, the standard settings and, on uninstall, the
users' choice of the full form.

The first two run once, on install: a later `bench migrate` re-applies neither, so a site owner's "Reset to Defaults" in
Customize Form or a role change on the stock workspace stays. The app's own workspace is a standard file of the module
"Sales Desk": `bench migrate` syncs it, and the uninstall removes it together with every Property Setter of that module.
"""

import frappe

from sales_desk.settings import MODULE, STOCK_WORKSPACE, STOCK_WORKSPACE_ROLE, missing, wanted
from sales_desk.simple_form import FULL_FORM_KEY


def after_install():
	hide_stock_workspace()
	apply_settings()


def before_uninstall():
	restore_stock_workspace()
	# The users' choice of the full form is a user default of this app; nothing else reads it.
	frappe.db.delete("DefaultValue", {"defkey": FULL_FORM_KEY})


def hide_stock_workspace():
	"""Only the role keeps seeing the stock workspace; a site that already set roles on it keeps its own.

	The role row is written directly, not through `Workspace.save`, which in developer mode would export the stock
	workspace into the ERPNext source."""
	if not frappe.db.exists("Workspace", STOCK_WORKSPACE) or stock_workspace_roles():
		return
	frappe.get_doc(
		{
			"doctype": "Has Role",
			"parenttype": "Workspace",
			"parentfield": "roles",
			"parent": STOCK_WORKSPACE,
			"role": STOCK_WORKSPACE_ROLE,
			"idx": 1,
		}
	).db_insert()
	frappe.clear_cache()


def restore_stock_workspace():
	"""Undo `hide_stock_workspace` when its role is still the only one; a site's own roles stay."""
	if stock_workspace_roles() != [STOCK_WORKSPACE_ROLE]:
		return
	frappe.db.delete("Has Role", {"parenttype": "Workspace", "parent": STOCK_WORKSPACE})
	frappe.clear_cache()


def stock_workspace_roles():
	return frappe.get_all(
		"Has Role",
		filters={"parenttype": "Workspace", "parent": STOCK_WORKSPACE},
		parent_doctype="Workspace",
		pluck="role",
		order_by="idx",
	)


def apply_settings():
	enabled_formats = set(frappe.get_all("Print Format", filters={"disabled": 0}, pluck="name"))
	settings = wanted(frappe.get_installed_apps(), enabled_formats)
	taken = {
		(row.doc_type, row.field_name or None, row.property)
		for row in frappe.get_all(
			"Property Setter",
			filters={"doc_type": ["in", {s.doctype for s in settings}]},
			fields=["doc_type", "field_name", "property"],
		)
	}
	for setting in missing(settings, taken):
		frappe.get_doc(
			{
				"doctype": "Property Setter",
				"doctype_or_field": "DocField" if setting.fieldname else "DocType",
				"doc_type": setting.doctype,
				"field_name": setting.fieldname,
				"property": setting.property,
				"value": setting.value,
				"property_type": setting.property_type,
				"module": MODULE,
			}
		).insert(ignore_permissions=True)
		frappe.clear_cache(doctype=setting.doctype)
