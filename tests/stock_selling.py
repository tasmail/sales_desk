"""The stock Selling workspace as the installed ERPNext ships it (its JSON file), compared with the record on the site:
every stock block and row must be there unchanged, whatever the app added."""

import json
from pathlib import Path

import frappe

from sales_desk.selling import BLOCK_IDS, TABLES, WORKSPACE, row_filters

META = {"name", "owner", "creation", "modified", "modified_by", "docstatus", "doctype", "idx", "parent"}
META |= {"parentfield", "parenttype"}


def shipped():
	path = Path(frappe.get_app_path("erpnext", "selling", "workspace", "selling", "selling.json"))
	return json.loads(path.read_text(encoding="utf-8"))


def value(v):
	return None if v in (None, "") else v


def is_ours(fieldname, row):
	if fieldname not in TABLES:
		return False
	_doctype, rows, key = TABLES[fieldname]
	return any(all(row.get(f) == v for f, v in row_filters(ours, key).items()) for ours in rows)


def assert_stock_intact(exact=False):
	"""Every stock block (in its order) and every stock row (in its order and with the same values) is on the site;
	with `exact`, nothing else is."""
	stock, site = shipped(), frappe.get_doc("Workspace", WORKSPACE)
	blocks = json.loads(site.content)
	if exact:
		assert not BLOCK_IDS & {b.get("id") for b in blocks}
	assert [b for b in blocks if b.get("id") not in BLOCK_IDS] == json.loads(stock["content"])
	for fieldname, rows in stock.items():
		# only the tables of the Workspace DocType: the file of ERPNext 16 also carries a list that is not one (`sidebar_items`)
		if not isinstance(rows, list) or not site.meta.get_field(fieldname):
			continue
		have = [row.as_dict() for row in site.get(fieldname)]
		if exact:
			assert not any(is_ours(fieldname, row) for row in have), fieldname
		have = [row for row in have if not is_ours(fieldname, row)]
		keys = [[k for k in row if k not in META] for row in rows]
		assert [{k: value(row.get(k)) for k in ks} for row, ks in zip(have, keys)] == [
			{k: value(row.get(k)) for k in ks} for row, ks in zip(rows, keys)
		], fieldname
		assert len(have) == len(rows), fieldname
	for field in ("title", "label", "module", "public", "is_hidden", "icon", "sequence_id", "parent_page"):
		assert value(site.get(field)) == value(stock.get(field)), field
