"""The update of the Home part on a site installed with the earlier one: only what the app added and the site owner
left as it was changes."""

import json

import frappe

from sales_desk.home import PART
from sales_desk.patches import update_home_part as patch

SHORTCUT = {"parenttype": "Workspace", "parent": PART.workspace, "parentfield": "shortcuts"}


def draft_filter():
	return frappe.db.get_value("Workspace Shortcut", {**SHORTCUT, "label": "Draft invoices"}, "stats_filter")


def content():
	return json.loads(frappe.db.get_value("Workspace", PART.workspace, "content"))


def rows():
	return frappe.get_all(
		"Workspace Shortcut",
		filters=SHORTCUT,
		fields=["label", "stats_filter"],
		order_by="idx",
		parent_doctype="Workspace",
	)


def earlier_part(blocks=patch.OLD_BLOCKS, stats_filter=patch.OLD_FILTER):
	"""The Home part as the earlier version installed it (the module links after the chart), with `blocks` of the
	module links and the draft counter with `stats_filter`."""
	frappe.db.set_value(
		"Workspace Shortcut", {**SHORTCUT, "label": "Draft invoices"}, "stats_filter", stats_filter
	)
	idx = max(row.idx for row in frappe.get_all("Workspace Shortcut", filters=SHORTCUT, fields=["idx"]))
	for i, row in enumerate(patch.OLD_SECTIONS, start=idx + 1):
		frappe.get_doc({"doctype": "Workspace Shortcut", **SHORTCUT, "idx": i, **row}).db_insert()
	page = content()
	top = len(PART.blocks)
	frappe.db.set_value(
		"Workspace", PART.workspace, "content", json.dumps(page[:top] + list(blocks) + page[top:])
	)


def test_the_earlier_part_left_as_it_was_becomes_the_current_one_and_a_second_run_changes_nothing():
	fresh = (content(), rows())
	earlier_part()
	patch.execute()
	assert (content(), rows()) == fresh
	assert json.loads(draft_filter()) == {"status": "Draft"}
	patch.execute()
	assert (content(), rows()) == fresh


def test_what_the_site_owner_changed_stays():
	moved = dict(patch.OLD_BLOCKS[2], data={**patch.OLD_BLOCKS[2]["data"], "col": 6})  # "Buying", made wider
	own = {"id": "own-block", "type": "shortcut", "data": {"shortcut_name": "Stock", "col": 4}}
	own_filter = json.dumps({"docstatus": 0, "customer": "X"})
	earlier_part(blocks=(*patch.OLD_BLOCKS[:2], moved, own, *patch.OLD_BLOCKS[3:]), stats_filter=own_filter)
	patch.execute()
	assert draft_filter() == own_filter
	assert [b for b in content() if b["id"] in {"own-block", moved["id"]} or b in patch.OLD_BLOCKS] == [
		moved,
		own,
	]
	labels = [row.label for row in rows()]
	assert [s["label"] for s in patch.OLD_SECTIONS if s["label"] in labels] == ["Buying", "Stock"]
