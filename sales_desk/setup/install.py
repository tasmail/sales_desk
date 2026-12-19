"""Install, migrate and uninstall steps: the stock Selling workspace per role and the standard settings.

The app's own workspace is a standard file of the module "Sales Desk": `bench migrate` syncs it, and the uninstall
removes it together with every Property Setter of that module.
"""

import frappe

from sales_desk.settings import MODULE, STOCK_WORKSPACE, STOCK_WORKSPACE_ROLE, missing, wanted


def after_install():
	hide_stock_workspace()
	apply_settings()


def after_migrate():
	apply_settings()


def before_uninstall():
	restore_stock_workspace()


def hide_stock_workspace():
	"""Only the role keeps seeing the stock workspace; a site that already set roles on it keeps its own."""
	if not frappe.db.exists("Workspace", STOCK_WORKSPACE):
		return
	workspace = frappe.get_doc("Workspace", STOCK_WORKSPACE)
	if workspace.roles:
		return
	workspace.append("roles", {"role": STOCK_WORKSPACE_ROLE})
	workspace.save(ignore_permissions=True)


def restore_stock_workspace():
	"""Undo `hide_stock_workspace` when its role is still the only one; a site's own roles stay."""
	if not frappe.db.exists("Workspace", STOCK_WORKSPACE):
		return
	workspace = frappe.get_doc("Workspace", STOCK_WORKSPACE)
	if [row.role for row in workspace.roles] != [STOCK_WORKSPACE_ROLE]:
		return
	workspace.roles = []
	workspace.save(ignore_permissions=True)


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
