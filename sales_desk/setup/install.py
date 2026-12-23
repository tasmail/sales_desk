"""Install, migrate and uninstall steps: the app's part of the stock Selling workspace and the standard settings.

The settings are applied once, on install: a later `bench migrate` does not re-apply them, so a site owner's "Reset to
Defaults" in Customize Form stays. The app's rows and blocks on the stock Selling workspace (see `sales_desk.selling`)
are added on install and after every migrate, because an ERPNext upgrade may replace that workspace. The app's number
cards and chart are standard files of the module "Sales Desk": `bench migrate` syncs them, and the uninstall removes
them together with every Property Setter of that module.
"""

import frappe

from sales_desk.selling import TABLES, WORKSPACE, missing_rows, row_filters, with_blocks, without_blocks
from sales_desk.settings import MODULE, missing, wanted


def after_install():
	extend_stock_workspace()
	apply_settings()


def after_migrate():
	extend_stock_workspace()


def before_uninstall():
	shrink_stock_workspace()


def extend_stock_workspace():
	"""Add the app's set when the stock workspace has none of its blocks (fresh, or just replaced by ERPNext); a page
	that has any of them is left as it is, so a second run changes nothing.

	The records are written directly, not through `Workspace.save`, which in developer mode would export the stock
	workspace into the ERPNext source; and `modified` stays, so a newer workspace that ERPNext ships is still synced."""
	if not frappe.db.exists("Workspace", WORKSPACE):
		return
	content = with_blocks(frappe.db.get_value("Workspace", WORKSPACE, "content"))
	if not content:
		return
	for fieldname, (doctype, rows, key) in TABLES.items():
		existing = child_rows(doctype, fieldname, [key, "idx"])
		idx = max((row.idx for row in existing), default=0)
		for row in missing_rows(rows, key, {row.get(key) for row in existing}):
			idx += 1
			frappe.get_doc(
				{
					"doctype": doctype,
					"parenttype": "Workspace",
					"parentfield": fieldname,
					"parent": WORKSPACE,
					"idx": idx,
					**row,
				}
			).db_insert()
	frappe.db.set_value("Workspace", WORKSPACE, "content", content, update_modified=False)
	clear_workspace_cache()


def shrink_stock_workspace():
	"""Remove from the stock workspace only the rows and blocks the app adds."""
	if not frappe.db.exists("Workspace", WORKSPACE):
		return
	for fieldname, (doctype, rows, key) in TABLES.items():
		for row in rows:
			frappe.db.delete(
				doctype,
				{
					"parenttype": "Workspace",
					"parent": WORKSPACE,
					"parentfield": fieldname,
					**row_filters(row, key),
				},
			)
	content = without_blocks(frappe.db.get_value("Workspace", WORKSPACE, "content"))
	if content:
		frappe.db.set_value("Workspace", WORKSPACE, "content", content, update_modified=False)
	clear_workspace_cache()


def child_rows(doctype, fieldname, fields):
	return frappe.get_all(
		doctype,
		filters={"parenttype": "Workspace", "parent": WORKSPACE, "parentfield": fieldname},
		fields=fields,
		parent_doctype="Workspace",
		order_by="idx",
	)


def clear_workspace_cache():
	frappe.clear_document_cache("Workspace", WORKSPACE)
	frappe.clear_cache()


def apply_settings(settings=None):
	"""Apply the settings (by default all the site should get) that the site has not set itself."""
	if settings is None:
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
