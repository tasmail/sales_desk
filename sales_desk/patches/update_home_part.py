"""Bring the app's Home part of an installed site up to date (the part is not added again where it is): the draft
invoices counter filters by status, and the row of links to the module pages goes. Only what the app added and the
site owner left as it was changes: a changed counter, a changed or moved section block and a row that a block of the
owner still shows stay."""

import json

import frappe

from sales_desk.home import ATTENTION, WORKSPACE
from sales_desk.setup.install import clear_workspace_cache, stock_keys
from sales_desk.workspace import block, header, link, row_filters, shortcut_names, without_unchanged

OLD_DRAFTS = {"label": "Draft invoices", "link_to": "Sales Invoice", "doc_view": "List"}
OLD_FILTER = json.dumps({"docstatus": 0})
NEW_FILTER = next(s["stats_filter"] for s in ATTENTION if s["label"] == OLD_DRAFTS["label"])
OLD_SECTIONS = tuple(
	link(name, "/app/" + name.lower()) for name in ("Selling", "Buying", "Stock", "Accounting")
)
OLD_BLOCKS = (
	header("sd-home-head-2", "Sections"),
	*(
		block(f"sd-home-page-{i}", "shortcut", 3, shortcut_name=s["label"])
		for i, s in enumerate(OLD_SECTIONS)
	),
)


def execute():
	if not frappe.db.exists("Workspace", WORKSPACE):
		return
	rows = {"parenttype": "Workspace", "parent": WORKSPACE, "parentfield": "shortcuts"}
	frappe.db.set_value(
		"Workspace Shortcut",
		{**rows, **OLD_DRAFTS, "stats_filter": OLD_FILTER},
		"stats_filter",
		NEW_FILTER,
		update_modified=False,
	)
	content = frappe.db.get_value("Workspace", WORKSPACE, "content")
	kept = without_unchanged(content, OLD_BLOCKS)
	if kept:
		frappe.db.set_value("Workspace", WORKSPACE, "content", kept, update_modified=False)
		content = kept
	shown = shortcut_names(content) | stock_keys(WORKSPACE, "shortcuts", "label")
	for row in OLD_SECTIONS:
		if row["label"] not in shown:
			frappe.db.delete("Workspace Shortcut", {**rows, **row_filters(row, "label")})
	clear_workspace_cache(WORKSPACE)
