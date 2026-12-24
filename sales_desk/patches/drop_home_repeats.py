"""Take off the Home page of an installed site the stock blocks of ERPNext 16 that repeat the app's part, and its
three system cards (see `sales_desk.home`). Only a block still exactly as shipped goes, and only while the app's block
that repeats it is on the page; the widget rows stay. A site on ERPNext 15 has none of these blocks."""

import frappe

from sales_desk.home import PART
from sales_desk.setup.install import clear_workspace_cache


def execute():
	content = PART.without_replaced(frappe.db.get_value("Workspace", PART.workspace, "content"))
	if content:
		frappe.db.set_value("Workspace", PART.workspace, "content", content, update_modified=False)
		clear_workspace_cache(PART.workspace)
