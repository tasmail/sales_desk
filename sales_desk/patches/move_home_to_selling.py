"""Move a site installed with the app's own "Sales Desk" pages to the stock Selling workspace: delete those pages and
the card the stock workspace already has as a shortcut, show the stock workspace to everyone again when its roles are
still exactly what the app set (a site's own roles stay), and add the app's rows and blocks to it."""

import frappe

from sales_desk.selling import PART, WORKSPACE
from sales_desk.setup.install import clear_workspace_cache, extend_stock_workspace

OLD_PAGES = ("Reference and Reports", "Sales Desk")  # the child first
OLD_CARD = "Sales Desk Orders to Deliver"
OLD_ROLE = "System Manager"  # the one role the app used to restrict the stock workspace to


def execute():
	for name in OLD_PAGES:
		frappe.delete_doc("Workspace", name, ignore_permissions=True, ignore_missing=True, force=True)
	frappe.delete_doc("Number Card", OLD_CARD, ignore_permissions=True, ignore_missing=True, force=True)
	roles = {"parenttype": "Workspace", "parentfield": "roles", "parent": WORKSPACE}
	if frappe.get_all("Has Role", filters=roles, parent_doctype="Workspace", pluck="role") == [OLD_ROLE]:
		frappe.db.delete("Has Role", roles)
		clear_workspace_cache(WORKSPACE)
	extend_stock_workspace(PART)
