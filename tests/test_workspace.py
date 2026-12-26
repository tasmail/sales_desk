"""The app's parts of the stock Selling and Home workspaces: shortcuts, number cards and charts agree with the layout
and link only to stock ERPNext; adding a part twice changes nothing and removing it leaves the stock content as it
was."""

import csv
import json
import re
from pathlib import Path

import pytest

import sales_desk
from sales_desk import home, selling
from sales_desk.workspace import block, link, missing_rows, row_filters, shortcut_names, without_unchanged

APP = Path(sales_desk.__file__).parent
MODULE = APP / "sales_desk"
PARTS = (selling.PART, home.PART)
COMPANY = 'frappe.defaults.get_user_default("Company")'
STOCK = [
	{"id": "ow595dYDrI", "type": "onboarding", "data": {"onboarding_name": "Selling", "col": 12}},
	{"id": "x7pLl-spS4", "type": "shortcut", "data": {"shortcut_name": "Item", "col": 3}},
]
# Labels of stock ERPNext records and pages, which ERPNext translates itself.
# Texts Frappe or ERPNext translate: our file must not give them another value (tests/integration/test_translations.py).
STOCK_LABELS = {"Total Stock Value"}
STOCK_LABELS |= {"New Invoice", "Quotations", "Create", "Lists", "Orders", "Invoices", "Customers", "Goods"}
SUBMITTED = ["docstatus", "=", 1]
THIS_MONTH = ["posting_date", "Timespan", "this month"]

parts = pytest.mark.parametrize("part", PARTS, ids=lambda part: part.workspace)


def slug(name):
	return name.lower().replace(" ", "_")


def load(kind, name):
	return json.loads((MODULE / kind / slug(name) / f"{slug(name)}.json").read_text(encoding="utf-8"))


def ours(rows):
	"""The rows whose record is the app's (the others are stock ERPNext records)."""
	return [
		row for row in rows if row.get("number_card_name", row.get("chart_name")).startswith("Sales Desk ")
	]


def laid_out(part, kind, key):
	return [b["data"][key] for b in part.blocks if b["type"] == kind]


def counters(part):
	return {
		s["label"]: (s["link_to"], json.loads(s["stats_filter"]))
		for s in part.shortcuts
		if s.get("doc_view") == "List"
	}


def card(row):
	"""What the app's card counts: (doctype, function, field, fixed filters)."""
	data = load("number_card", row["number_card_name"])
	return (
		data["document_type"],
		data["function"],
		data.get("aggregate_function_based_on"),
		[f[1:4] for f in json.loads(data["filters_json"])],
	)


@parts
def test_the_blocks_go_on_top_once_and_come_off_cleanly(part):
	content = part.with_blocks(json.dumps(STOCK))
	assert json.loads(content) == list(part.blocks) + STOCK
	assert part.with_blocks(content) is None  # a second run changes nothing
	assert json.loads(part.without_blocks(content)) == STOCK
	assert part.without_blocks(json.dumps(STOCK)) is None
	assert json.loads(part.with_blocks(None)) == list(part.blocks)


def test_a_widget_the_page_shows_itself_is_not_shown_twice():
	# The Home of ERPNext 16 lays out the stock value card itself: the app's block of the same card is left out.
	part = home.PART
	stock_card = block("stock-card", "number_card", 3, number_card_name="Total Stock Value")
	ours_card = next(b for b in part.blocks if b["data"].get("number_card_name") == "Total Stock Value")
	page = STOCK + [stock_card]
	content = part.with_blocks(json.dumps(page))
	assert json.loads(content) == [b for b in part.blocks if b != ours_card] + page
	assert part.without_repeats(content) is None
	assert json.loads(part.without_blocks(content)) == page
	# a site installed before the rule has both; a block the site owner changed or the only one of a widget stays
	both = list(part.blocks) + page
	assert json.loads(part.without_repeats(json.dumps(both))) == json.loads(content)
	changed = [{**b, "data": {**b["data"], "col": 6}} if b == ours_card else b for b in part.blocks]
	assert part.without_repeats(json.dumps(changed + page)) is None
	assert part.without_repeats(json.dumps(list(part.blocks) + STOCK)) is None
	assert part.without_repeats(None) is None


def test_the_home_of_erpnext_16_loses_what_repeats_the_part_and_the_system_cards_and_gets_them_back():
	part = home.PART
	replaced = [stock for stock, _ours in part.replaced]
	by_id = {b["id"]: b for b in part.blocks}
	# each replaced button and card has the app's block that shows the same; the system cards have none
	same = {"New Sales Invoice": "New Invoice", "New Payment Entry": "Receive Payment"}
	same |= {"Orders to Deliver": "Customer orders", "Purchases to Receive": "Orders to suppliers"}
	for stock, ours in part.replaced:
		name = stock["data"].get("shortcut_name") or stock["data"]["number_card_name"]
		assert (by_id[ours]["data"]["shortcut_name"] if ours else None) == same.get(name), name
	assert {s["data"]["number_card_name"] for s, ours in part.replaced if not ours} == {
		"Users",
		"Error Logs",
		"Failed Scheduled Jobs",
	}
	kept = block("797d6b3896", "chart", 6, chart_name="Profit and Loss")
	shipped = [replaced[0], STOCK[0], replaced[1], kept, *replaced[2:]]
	content = part.with_blocks(json.dumps(shipped))
	assert json.loads(content) == [*part.blocks, STOCK[0], kept]
	assert part.without_replaced(content) is None  # a second run changes nothing
	assert json.loads(part.with_replaced(part.without_blocks(content), json.dumps(shipped))) == shipped
	assert part.with_replaced(json.dumps(shipped), json.dumps(shipped)) is None
	assert part.with_replaced(json.dumps(STOCK), json.dumps(STOCK)) is None  # ERPNext 15 ships none of them
	# a block the site owner changed stays, and so does one whose counterpart the owner took off the page
	wider = {**replaced[0], "data": {**replaced[0]["data"], "col": 6}}
	no_button = [b for b in part.blocks if b["id"] != "sd-home-new-2"]
	page = [*no_button, wider, replaced[1], replaced[4]]
	assert json.loads(part.without_replaced(json.dumps(page))) == [*no_button, wider, replaced[1]]
	assert selling.PART.without_replaced(json.dumps(shipped)) is None


def test_the_home_of_erpnext_16_fills_its_rows_without_the_replaced_blocks():
	part = home.PART
	replaced = [stock for stock, _ours in part.replaced]
	resized = [stock for stock, _col in part.resized]
	chart = block("797d6b3896", "chart", 6, chart_name="Profit and Loss")
	year = [block(f"year-{i}", "number_card", 3, number_card_name=f"Year {i}") for i in range(4)]
	shipped = [*replaced[:2], *resized[:4], chart, chart, *year, *replaced[2:4], *resized[4:], *replaced[4:]]
	page = [b for b in json.loads(part.with_blocks(json.dumps(shipped))) if b["id"] not in part.block_ids]
	# every row of the 12 columns is full: two rows of buttons, the charts, four cards, two rows of three cards
	cols = [b["data"]["col"] for b in page]
	assert cols == [6, 6, 6, 6, 6, 6, 3, 3, 3, 3, 4, 4, 4, 4, 4, 4]
	assert [(b["id"], b["type"]) for b in page] == [
		(b["id"], b["type"]) for b in shipped if b not in replaced
	]
	content = json.dumps([*part.blocks, *page])
	assert part.without_replaced(content) is None  # a second run changes nothing
	assert json.loads(part.with_replaced(part.without_blocks(content), json.dumps(shipped))) == shipped
	# a site that lost the blocks before the widths came gets the widths; a width the owner set stays
	owner = {**resized[0], "data": {**resized[0]["data"], "col": 12}}
	earlier = [*part.blocks, owner, *resized[1:]]
	fitted = json.loads(part.without_replaced(json.dumps(earlier)))[len(part.blocks) :]
	assert [b["data"]["col"] for b in fitted] == [12, 6, 6, 6, 4, 4, 4, 4, 4, 4]
	# while a replaced block stays on the page (the owner changed it), the widths stay as shipped
	kept = {**replaced[0], "data": {**replaced[0]["data"], "col": 6}}
	assert part.without_replaced(json.dumps([*part.blocks, kept, *resized])) is None
	assert part.without_replaced(json.dumps([*part.blocks, *STOCK])) is None  # ERPNext 15 has none of them


@parts
def test_a_page_with_some_of_the_blocks_is_left_alone(part):
	# The site owner removed or moved some of the app's blocks: that choice stays.
	moved = STOCK + list(part.blocks[1:])
	assert part.with_blocks(json.dumps(moved)) is None


def test_only_the_missing_rows_are_added_and_only_the_apps_rows_are_removed():
	doctype, rows, key = selling.PART.tables["shortcuts"]
	assert doctype == "Workspace Shortcut" and key == "label"
	assert missing_rows(rows, key, {"Orders", "Item"}) == [r for r in rows if r["label"] != "Orders"]
	assert row_filters(rows[0], key) == {"label": "New Order", "link_to": "Sales Order", "doc_view": "New"}
	assert row_filters(link("Selling", "/app/selling"), key) == {"label": "Selling", "url": "/app/selling"}
	assert row_filters(selling.NUMBER_CARDS[0], "number_card_name") == {
		"number_card_name": "Sales Desk Sales This Month"
	}


def test_the_block_ids_are_the_apps_and_never_shared_between_pages():
	ids = [b["id"] for part in PARTS for b in part.blocks]
	assert len(set(ids)) == len(ids) and all(i.startswith("sd-") for i in ids)
	assert all(i.startswith("sd-home-") for i in home.PART.block_ids)


@parts
def test_every_widget_is_laid_out_once(part):
	assert laid_out(part, "shortcut", "shortcut_name") == [s["label"] for s in part.shortcuts]
	assert laid_out(part, "number_card", "number_card_name") == [c["label"] for c in part.number_cards]
	assert laid_out(part, "chart", "chart_name") == [c["label"] for c in part.charts]
	assert {b["type"] for b in part.blocks} == {"header", "shortcut", "number_card", "chart"}
	for fieldname, (_doctype, rows, key) in part.tables.items():
		assert len({r[key] for r in rows}) == len({r["label"] for r in rows}) == len(rows), fieldname


@parts
def test_every_text_is_translated(part):
	translated = {row[0] for row in csv.reader((APP / "translations" / "uk.csv").open(encoding="utf-8"))}
	headers = [re.sub(r"<[^>]+>", "", text) for text in laid_out(part, "header", "text")]
	texts = [s["label"] for s in part.shortcuts] + [s["format"] for s in part.shortcuts if s.get("format")]
	texts += [c["label"] for c in part.number_cards + part.charts] + headers
	assert set(texts) - STOCK_LABELS <= translated
	assert not translated & STOCK_LABELS


@parts
def test_the_apps_cards_and_charts_count_for_the_default_company(part):
	for row in ours(part.number_cards):
		data = load("number_card", row["number_card_name"])
		assert data["name"] == row["number_card_name"] and data["module"] == "Sales Desk"
		assert data["is_standard"] == data["is_public"] == 1
		assert data["type"] == "Document Type" and not data["show_percentage_stats"]
		doctype = data["document_type"]
		assert json.loads(data["dynamic_filters_json"]) == [[doctype, "company", "=", COMPANY]]
		assert all(f[0] == doctype and f[4] is False for f in json.loads(data["filters_json"]))
	for row in ours(part.charts):
		data = load("dashboard_chart", row["chart_name"])
		assert data["module"] == "Sales Desk" and data["is_standard"] == data["is_public"] == 1


def test_every_card_and_chart_record_of_the_app_is_on_a_page():
	files = {path.stem for path in (MODULE / "number_card").iterdir()}
	assert files == {slug(c["number_card_name"]) for p in PARTS for c in ours(p.number_cards)}
	files = {path.stem for path in (MODULE / "dashboard_chart").iterdir()}
	assert files == {slug(c["chart_name"]) for p in PARTS for c in ours(p.charts)}


def test_the_selling_create_shortcuts_open_a_new_document():
	create = [s for s in selling.SHORTCUTS if s["doc_view"] == "New"]
	assert [(s["label"], s["link_to"]) for s in create] == [
		("New Order", "Sales Order"),
		("New Invoice", "Sales Invoice"),
		("New Quotation", "Quotation"),
		("New Customer", "Customer"),
	]
	assert not any(s.get("stats_filter") for s in create)


def test_each_selling_counter_is_the_filter_of_the_list_it_opens():
	# The stock shortcut counts with `stats_filter` and opens the list with the same filter.
	assert counters(selling.PART) == {
		"Orders": ("Sales Order", {"status": ["in", ["To Deliver and Bill", "To Bill", "To Deliver"]]}),
		"Invoices": ("Sales Invoice", {"docstatus": 1, "outstanding_amount": [">", 0]}),
		"Delivery notes": ("Delivery Note", {"docstatus": 0}),
		"Quotations": ("Quotation", {"status": ["in", ["Open", "Replied", "Partially Ordered"]]}),
		"Customers": ("Customer", {"disabled": 0}),
		"Goods": ("Item", {"disabled": 0, "is_sales_item": 1}),
	}
	for shortcut in selling.SHORTCUTS:
		if shortcut["doc_view"] == "List":
			assert shortcut["color"] and "{}" in shortcut["format"]


def test_the_selling_number_cards_and_what_they_count():
	assert {row["label"]: card(row) for row in selling.NUMBER_CARDS} == {
		"Sales This Month": ("Sales Invoice", "Sum", "base_grand_total", [SUBMITTED, THIS_MONTH]),
		"Sales Today": (
			"Sales Invoice",
			"Sum",
			"base_grand_total",
			[SUBMITTED, ["posting_date", "Timespan", "today"]],
		),
		"Unpaid Amount": (
			"Sales Invoice",
			"Sum",
			"outstanding_amount",
			[SUBMITTED, ["outstanding_amount", ">", 0]],
		),
		"Overdue Invoices": (
			"Sales Invoice",
			"Count",
			None,
			[SUBMITTED, ["status", "in", ["Overdue", "Overdue and Discounted"]]],
		),
	}
	assert all(
		row["label"] == load("number_card", row["number_card_name"])["label"] for row in selling.NUMBER_CARDS
	)


def test_the_weekly_sales_chart():
	assert list(selling.CHARTS) == [{"chart_name": "Sales Desk Weekly Sales", "label": "Weekly Sales"}]
	chart = load("dashboard_chart", "Sales Desk Weekly Sales")
	assert chart["name"] == chart["chart_name"] == "Sales Desk Weekly Sales"
	assert (chart["document_type"], chart["chart_type"], chart["value_based_on"], chart["based_on"]) == (
		"Sales Invoice",
		"Sum",
		"base_grand_total",
		"posting_date",
	)
	assert (chart["time_interval"], chart["timeseries"], chart["type"]) == ("Weekly", 1, "Bar")
	assert json.loads(chart["filters_json"]) == [["Sales Invoice", "docstatus", "=", 1, False]]
	assert json.loads(chart["dynamic_filters_json"]) == [["Sales Invoice", "company", "=", COMPANY]]


def test_the_home_daily_work_opens_a_new_document():
	assert [(s["label"], s["link_to"], s["doc_view"]) for s in home.DAILY] == [
		("New Order", "Sales Order", "New"),
		("New Invoice", "Sales Invoice", "New"),
		("Receive Payment", "Payment Entry", "New"),
		("Order from Supplier", "Purchase Order", "New"),
	]


def test_each_home_counter_is_the_filter_of_the_list_it_opens():
	assert counters(home.PART) == {
		"Customer invoices": ("Sales Invoice", {"status": ["in", ["Overdue", "Overdue and Discounted"]]}),
		"Supplier invoices": ("Purchase Invoice", {"status": "Overdue"}),
		"Draft invoices": ("Sales Invoice", {"status": "Draft"}),
		"Customer orders": ("Sales Order", {"status": ["in", ["To Deliver and Bill", "To Deliver"]]}),
		"Orders to suppliers": ("Purchase Order", {"status": ["in", ["To Receive and Bill", "To Receive"]]}),
		"Purchase requests": ("Material Request", {"status": "Pending"}),
	}
	assert [(s["color"], s["format"]) for s in home.ATTENTION] == [
		("Red", "{} overdue"),
		("Red", "{} overdue"),
		("Yellow", "{} not submitted"),
		("Orange", "{} to deliver"),
		("Blue", "{} to receive"),
		("Grey", "{} pending"),
	]


def test_the_home_has_no_links_to_the_module_pages():
	# A link is shown to every user, also to one who may not open the page; the sidebar has the pages.
	assert not [s for s in home.PART.shortcuts if s["type"] == "URL"]


def test_only_the_blocks_left_as_listed_are_removed():
	listed = [{"id": "a", "type": "shortcut", "data": {"shortcut_name": "A", "col": 3}}]
	changed = [{"id": "a", "type": "shortcut", "data": {"shortcut_name": "A", "col": 6}}]
	assert json.loads(without_unchanged(json.dumps(listed + STOCK), listed)) == STOCK
	assert without_unchanged(json.dumps(changed + STOCK), listed) is None
	assert without_unchanged(None, listed) is None
	assert shortcut_names(json.dumps(changed + STOCK)) == {"A", "Item"}


def test_the_home_figures_reuse_the_selling_cards_and_the_stock_value_card():
	rows = {row["label"]: row["number_card_name"] for row in home.NUMBER_CARDS}
	assert rows == {
		"Sales This Month": "Sales Desk Sales This Month",
		"Received This Month": "Sales Desk Received This Month",
		"Customers Owe": "Sales Desk Unpaid Amount",
		"Purchases This Month": "Sales Desk Purchases This Month",
		"Owed to Suppliers": "Sales Desk Owed to Suppliers",
		"Total Stock Value": "Total Stock Value",  # ERPNext's own card
	}
	assert {row["label"]: card(row) for row in ours(home.NUMBER_CARDS)} == {
		"Sales This Month": ("Sales Invoice", "Sum", "base_grand_total", [SUBMITTED, THIS_MONTH]),
		"Received This Month": (
			"Payment Entry",
			"Sum",
			"base_received_amount",
			[SUBMITTED, ["payment_type", "=", "Receive"], THIS_MONTH],
		),
		"Customers Owe": (
			"Sales Invoice",
			"Sum",
			"outstanding_amount",
			[SUBMITTED, ["outstanding_amount", ">", 0]],
		),
		"Purchases This Month": ("Purchase Invoice", "Sum", "base_grand_total", [SUBMITTED, THIS_MONTH]),
		"Owed to Suppliers": (
			"Purchase Invoice",
			"Sum",
			"outstanding_amount",
			[SUBMITTED, ["outstanding_amount", ">", 0]],
		),
	}


def test_the_home_chart_is_the_stock_monthly_sales_chart():
	assert list(home.CHARTS) == [{"chart_name": "Outgoing Bills (Sales Invoice)", "label": "Sales by Month"}]


def test_the_home_layout_follows_the_design():
	order = [(b["type"], b["data"]["col"]) for b in home.BLOCKS]
	assert order == [
		("header", 12),
		*[("shortcut", 3)] * 4,
		*[("number_card", 4)] * 6,
		("header", 12),
		*[("shortcut", 4)] * 6,
		("chart", 12),
	]
	headers = [re.sub(r"<[^>]+>", "", text) for text in laid_out(home.PART, "header", "text")]
	assert headers == ["Daily work", "Needs attention"]
