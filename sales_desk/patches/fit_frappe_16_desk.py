"""Bring a site installed before the Frappe 16 Desk work up to date: the wider name column of the Item list where the
site has no width of its own, and one stock value card on Home instead of two (the stock one of ERPNext 16 stays; a
block the site owner changed stays too). A site on Frappe 15 gets no setting (its Report View reads the width) and
keeps its page, which has no card twice."""

import frappe

from sales_desk.settings import item_list_settings
from sales_desk.setup.install import PARTS, apply_settings, clear_workspace_cache


def execute():
	apply_settings(item_list_settings(frappe.__version__))
	for part in PARTS:
		content = part.without_repeats(frappe.db.get_value("Workspace", part.workspace, "content"))
		if content:
			frappe.db.set_value("Workspace", part.workspace, "content", content, update_modified=False)
			clear_workspace_cache(part.workspace)
