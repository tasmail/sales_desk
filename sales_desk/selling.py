"""The app's part of the stock "Selling" workspace, as plain data (no Frappe import), so that unit tests can check it.

Frappe v15 cannot extend a standard workspace declaratively, so the app adds its rows and blocks to the stock record on
install and after every migrate (an ERPNext upgrade that ships a new version of the workspace replaces the record).
The app's set is added, at the top of the page, only when the page has none of its blocks (a fresh install, or a
record ERPNext has just replaced); a page that has any of them is left alone, so a site owner who removes or changes
some of the app's blocks keeps that. Nothing of the stock or the site owner's content is changed or removed. The
uninstall removes only what is listed here.

The stock workspace counts the orders to deliver in its "Sales Order" shortcut, so the app has no card for that figure.
"""

import json

WORKSPACE = "Selling"


def _shortcut(label, doctype, view="New", **extra):
	return {"type": "DocType", "doc_view": view, "label": label, "link_to": doctype, **extra}


def _counter(label, doctype, color, fmt, stats_filter):
	return _shortcut(label, doctype, "List", color=color, format=fmt, stats_filter=json.dumps(stats_filter))


SHORTCUTS = (
	_shortcut("New Order", "Sales Order"),
	_shortcut("New Invoice", "Sales Invoice"),
	_shortcut("New Quotation", "Quotation"),
	_shortcut("New Customer", "Customer"),
	_counter(
		"Orders",
		"Sales Order",
		"Blue",
		"{} in work",
		{"status": ["in", ["To Deliver and Bill", "To Bill", "To Deliver"]]},
	),
	_counter(
		"Invoices", "Sales Invoice", "Orange", "{} unpaid", {"docstatus": 1, "outstanding_amount": [">", 0]}
	),
	_counter("Delivery notes", "Delivery Note", "Yellow", "{} drafts", {"docstatus": 0}),
	_counter(
		"Quotations",
		"Quotation",
		"Purple",
		"{} open",
		{"status": ["in", ["Open", "Replied", "Partially Ordered"]]},
	),
	_counter("Customers", "Customer", "Grey", "{} active", {"disabled": 0}),
	_counter("Goods", "Item", "Grey", "{} for sale", {"disabled": 0, "is_sales_item": 1}),
)

# The layout finds a card or a chart by its label; the record name carries the app's prefix.
NUMBER_CARDS = tuple(
	{"number_card_name": "Sales Desk " + label, "label": label}
	for label in ("Sales This Month", "Sales Today", "Unpaid Amount", "Overdue Invoices")
)
CHARTS = ({"chart_name": "Sales Desk Weekly Sales", "label": "Weekly Sales"},)

# Child table of the workspace: (row doctype, rows, the field that identifies a row).
TABLES = {
	"shortcuts": ("Workspace Shortcut", SHORTCUTS, "label"),
	"number_cards": ("Workspace Number Card", NUMBER_CARDS, "number_card_name"),
	"charts": ("Workspace Chart", CHARTS, "chart_name"),
}


def _block(block_id, kind, col, **data):
	return {"id": block_id, "type": kind, "data": {**data, "col": col}}


def _header(block_id, text):
	return _block(block_id, "header", 12, text=f'<span class="h4"><b>{text}</b></span>')


BLOCKS = (
	_header("sd-head-0", "Create"),
	*(_block(f"sd-new-{i}", "shortcut", 3, shortcut_name=s["label"]) for i, s in enumerate(SHORTCUTS[:4])),
	*(
		_block(f"sd-number-{i}", "number_card", 3, number_card_name=c["label"])
		for i, c in enumerate(NUMBER_CARDS)
	),
	*(_block(f"sd-chart-{i}", "chart", 12, chart_name=c["label"]) for i, c in enumerate(CHARTS)),
	_header("sd-head-1", "Lists"),
	*(_block(f"sd-list-{i}", "shortcut", 4, shortcut_name=s["label"]) for i, s in enumerate(SHORTCUTS[4:])),
)
BLOCK_IDS = {block["id"] for block in BLOCKS}


def missing_rows(rows, key, existing):
	"""The app's rows whose identifying value the workspace does not have yet."""
	return [row for row in rows if row[key] not in existing]


def row_filters(row, key):
	"""What identifies a row the app added: its key and, for a shortcut, what it opens."""
	return {field: row[field] for field in (key, "link_to", "doc_view") if field in row}


def with_blocks(content):
	"""The page content with the app's blocks on top, or None when the page has any of them already."""
	blocks = json.loads(content or "[]")
	if BLOCK_IDS & {block.get("id") for block in blocks}:
		return None
	return json.dumps(list(BLOCKS) + blocks)


def without_blocks(content):
	"""The page content without the app's blocks, or None when it has none of them."""
	blocks = json.loads(content or "[]")
	kept = [block for block in blocks if block.get("id") not in BLOCK_IDS]
	return json.dumps(kept) if len(kept) != len(blocks) else None
