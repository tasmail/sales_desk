"""A stock workspace as the installed ERPNext ships it (its JSON file), compared with the record on the site: every
stock block and row must be there unchanged, whatever the app added."""

import json
from pathlib import Path

import frappe

from sales_desk.workspace import row_filters, swapped, wide

META = {"name", "owner", "creation", "modified", "modified_by", "docstatus", "doctype", "idx", "parent"}
META |= {"parentfield", "parenttype"}


def shipped(part):
	slug = frappe.scrub(part.workspace)
	module = frappe.db.get_value("Workspace", part.workspace, "module")
	path = Path(frappe.get_module_path(module), "workspace", slug, f"{slug}.json")
	return json.loads(path.read_text(encoding="utf-8"))


def value(v):
	return None if v in (None, "") else v


def is_ours(part, fieldname, row):
	if fieldname not in part.tables:
		return False
	_doctype, rows, key = part.tables[fieldname]
	if row.get(key) in {r.get(key) for r in shipped(part)[fieldname]}:
		return False  # a row ERPNext ships itself (the stock value card of Home in ERPNext 16) is stock
	return any(all(row.get(f) == v for f, v in row_filters(ours, key).items()) for ours in rows)


def assert_stock_intact(part, exact=False):
	"""Every stock block (in its order) but those the part replaces, at the width the part gives it, and every stock
	row (in its order and with the same values) is on the site; with `exact`, the page is as shipped and nothing else
	is there."""
	stock, site = shipped(part), frappe.get_doc("Workspace", part.workspace)
	blocks = json.loads(site.content)
	if exact:
		assert not part.block_ids & {b.get("id") for b in blocks}
	expected = json.loads(stock["content"])
	if not exact:
		replaced = [block for block, _ours in part.replaced]
		resized = [(block, wide(block, col)) for block, col in part.resized]
		expected = swapped([b for b in expected if b not in replaced], resized)
	assert [b for b in blocks if b.get("id") not in part.block_ids] == expected
	for fieldname, rows in stock.items():
		# only the tables of the Workspace DocType: the file of ERPNext 16 also carries a list that is not one (`sidebar_items`)
		if not isinstance(rows, list) or not site.meta.get_field(fieldname):
			continue
		have = [row.as_dict() for row in site.get(fieldname)]
		if exact:
			assert not any(is_ours(part, fieldname, row) for row in have), fieldname
		have = [row for row in have if not is_ours(part, fieldname, row)]
		keys = [[k for k in row if k not in META] for row in rows]
		assert [{k: value(row.get(k)) for k in ks} for row, ks in zip(have, keys)] == [
			{k: value(row.get(k)) for k in ks} for row, ks in zip(rows, keys)
		], fieldname
		assert len(have) == len(rows), fieldname
	for field in ("title", "label", "module", "public", "is_hidden", "icon", "sequence_id", "parent_page"):
		assert value(site.get(field)) == value(stock.get(field)), field
