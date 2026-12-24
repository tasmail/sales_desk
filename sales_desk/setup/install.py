"""Install, migrate and uninstall steps: the app's parts of the stock Selling and Home workspaces and the standard
settings.

The settings, and the default app of Frappe 16 that opens Home after the login, are applied once, on install: a later
`bench migrate` does not re-apply them, so a site owner's "Reset to Defaults" in Customize Form stays. The app's rows and blocks on the stock workspaces (see `sales_desk.workspace`) are
added on install and after every migrate, because an ERPNext upgrade may replace a workspace; the same migrate brings
a part the app has newly added to a site that installed the app before it. The app's number cards and chart are
standard files of the module "Sales Desk": `bench migrate` syncs them, and the uninstall removes them together with
every Property Setter of that module.
"""

import json
from pathlib import Path

import frappe

from sales_desk import home, selling
from sales_desk.settings import MODULE, default_app, missing, wanted
from sales_desk.workspace import missing_rows, row_filters

PARTS = (selling.PART, home.PART)


def after_install():
	extend_stock_workspaces()
	apply_settings()
	apply_default_app()


def after_migrate():
	extend_stock_workspaces()


def before_uninstall():
	for part in PARTS:
		shrink_stock_workspace(part)


def extend_stock_workspaces():
	for part in PARTS:
		extend_stock_workspace(part)


def extend_stock_workspace(part):
	"""Add the app's set when the stock workspace has none of its blocks (fresh, or just replaced by ERPNext); a page
	that has any of them is left as it is, so a second run changes nothing.

	The records are written directly, not through `Workspace.save`, which in developer mode would export the stock
	workspace into the ERPNext source; and `modified` stays, so a newer workspace that ERPNext ships is still synced."""
	if not frappe.db.exists("Workspace", part.workspace):
		return
	content = part.with_blocks(frappe.db.get_value("Workspace", part.workspace, "content"))
	if not content:
		return
	for fieldname, (doctype, rows, key) in part.tables.items():
		existing = child_rows(part.workspace, doctype, fieldname, [key, "idx"])
		idx = max((row.idx for row in existing), default=0)
		for row in missing_rows(rows, key, {row.get(key) for row in existing}):
			idx += 1
			frappe.get_doc(
				{
					"doctype": doctype,
					"parenttype": "Workspace",
					"parentfield": fieldname,
					"parent": part.workspace,
					"idx": idx,
					**row,
				}
			).db_insert()
	frappe.db.set_value("Workspace", part.workspace, "content", content, update_modified=False)
	clear_workspace_cache(part.workspace)


def shrink_stock_workspace(part):
	"""Remove from the stock workspace only the rows and blocks the app adds, and lay out again the stock blocks it
	replaced."""
	if not frappe.db.exists("Workspace", part.workspace):
		return
	for fieldname, (doctype, rows, key) in part.tables.items():
		stock = stock_keys(part.workspace, fieldname, key)
		for row in rows:
			if row[key] in stock:
				continue  # ERPNext ships this row itself (the stock value card of Home in ERPNext 16): it stays
			frappe.db.delete(
				doctype,
				{
					"parenttype": "Workspace",
					"parent": part.workspace,
					"parentfield": fieldname,
					**row_filters(row, key),
				},
			)
	content = frappe.db.get_value("Workspace", part.workspace, "content")
	content = part.without_blocks(content) or content
	content = part.with_replaced(content, shipped(part.workspace).get("content")) or content
	frappe.db.set_value("Workspace", part.workspace, "content", content, update_modified=False)
	clear_workspace_cache(part.workspace)


def stock_keys(workspace, fieldname, key):
	"""The identifying values of the rows the workspace has in the file its own app ships."""
	return {row.get(key) for row in shipped(workspace).get(fieldname) or []}


def shipped(workspace):
	"""The workspace as the file of its own app has it ({} when there is no file)."""
	slug = frappe.scrub(workspace)
	module = frappe.db.get_value("Workspace", workspace, "module")
	path = Path(frappe.get_module_path(module), "workspace", slug, f"{slug}.json")
	return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def child_rows(workspace, doctype, fieldname, fields):
	return frappe.get_all(
		doctype,
		filters={"parenttype": "Workspace", "parent": workspace, "parentfield": fieldname},
		fields=fields,
		parent_doctype="Workspace",
		order_by="idx",
	)


def clear_workspace_cache(workspace):
	frappe.clear_document_cache("Workspace", workspace)
	frappe.clear_cache()


def apply_settings(settings=None):
	"""Apply the settings (by default all the site should get) that the site has not set itself."""
	if settings is None:
		enabled_formats = set(frappe.get_all("Print Format", filters={"disabled": 0}, pluck="name"))
		settings = wanted(frappe.get_installed_apps(), enabled_formats, frappe.__version__)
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


def apply_default_app():
	"""Make ERPNext the app that opens after the login (its Home page) on Frappe 16, where the site has chosen none."""
	app = default_app(frappe.__version__, frappe.db.get_single_value("System Settings", "default_app"))
	if app:
		frappe.db.set_single_value("System Settings", "default_app", app)
