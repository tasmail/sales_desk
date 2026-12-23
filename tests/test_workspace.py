"""The app's part of the stock Selling workspace: shortcuts, number cards and the chart agree with the layout and link
only to stock ERPNext; adding it twice changes nothing and removing it leaves the stock content as it was."""

import csv
import json
import re
from pathlib import Path

import sales_desk
from sales_desk.selling import (
	BLOCK_IDS,
	BLOCKS,
	CHARTS,
	NUMBER_CARDS,
	SHORTCUTS,
	TABLES,
	missing_rows,
	row_filters,
	with_blocks,
	without_blocks,
)

APP = Path(sales_desk.__file__).parent
MODULE = APP / "sales_desk"
COMPANY = 'frappe.defaults.get_user_default("Company")'
HOME = {"shortcuts": SHORTCUTS, "number_cards": NUMBER_CARDS, "charts": CHARTS, "content": json.dumps(BLOCKS)}
STOCK = [
	{"id": "ow595dYDrI", "type": "onboarding", "data": {"onboarding_name": "Selling", "col": 12}},
	{"id": "x7pLl-spS4", "type": "shortcut", "data": {"shortcut_name": "Item", "col": 3}},
]


def load(kind, name):
	slug = name.lower().replace(" ", "_")
	return json.loads((MODULE / kind / slug / f"{slug}.json").read_text(encoding="utf-8"))


def blocks(workspace, kind, key):
	return [block["data"][key] for block in json.loads(workspace["content"]) if block["type"] == kind]


def test_the_blocks_go_on_top_once_and_come_off_cleanly():
	content = with_blocks(json.dumps(STOCK))
	assert json.loads(content) == list(BLOCKS) + STOCK
	assert with_blocks(content) is None  # a second run changes nothing
	assert json.loads(without_blocks(content)) == STOCK
	assert without_blocks(json.dumps(STOCK)) is None
	assert json.loads(with_blocks(None)) == list(BLOCKS)


def test_a_page_with_some_of_the_blocks_is_left_alone():
	# The site owner removed or moved some of the app's blocks: that choice stays.
	moved = STOCK + [block for block in BLOCKS if block["id"] != "sd-chart-0"]
	assert with_blocks(json.dumps(moved)) is None


def test_only_the_missing_rows_are_added_and_only_the_apps_rows_are_removed():
	doctype, rows, key = TABLES["shortcuts"]
	assert doctype == "Workspace Shortcut" and key == "label"
	assert missing_rows(rows, key, {"Orders", "Item"}) == [r for r in rows if r["label"] != "Orders"]
	assert row_filters(rows[0], key) == {"label": "New Order", "link_to": "Sales Order", "doc_view": "New"}
	assert row_filters(NUMBER_CARDS[0], "number_card_name") == {
		"number_card_name": "Sales Desk Sales This Month"
	}
	assert len(BLOCK_IDS) == len(BLOCKS) and all(i.startswith("sd-") for i in BLOCK_IDS)


def test_the_create_shortcuts_open_a_new_document():
	create = [s for s in HOME["shortcuts"] if s["doc_view"] == "New"]
	assert [(s["label"], s["link_to"]) for s in create] == [
		("New Order", "Sales Order"),
		("New Invoice", "Sales Invoice"),
		("New Quotation", "Quotation"),
		("New Customer", "Customer"),
	]
	assert not any(s.get("stats_filter") for s in create)


def test_each_list_counter_is_the_filter_of_the_list_it_opens():
	# The stock shortcut counts with `stats_filter` and opens the list with the same filter.
	lists = {
		s["label"]: (s["link_to"], json.loads(s["stats_filter"]))
		for s in HOME["shortcuts"]
		if s["doc_view"] == "List"
	}
	assert lists == {
		"Orders": ("Sales Order", {"status": ["in", ["To Deliver and Bill", "To Bill", "To Deliver"]]}),
		"Invoices": ("Sales Invoice", {"docstatus": 1, "outstanding_amount": [">", 0]}),
		"Delivery notes": ("Delivery Note", {"docstatus": 0}),
		"Quotations": ("Quotation", {"status": ["in", ["Open", "Replied", "Partially Ordered"]]}),
		"Customers": ("Customer", {"disabled": 0}),
		"Goods": ("Item", {"disabled": 0, "is_sales_item": 1}),
	}
	for shortcut in HOME["shortcuts"]:
		if shortcut["doc_view"] == "List":
			assert shortcut["color"] and "{}" in shortcut["format"]


def test_the_number_cards_and_what_they_count():
	cards = {}
	for row in HOME["number_cards"]:
		# The layout finds a widget by its label; the record name carries the app's prefix.
		card = load("number_card", row["number_card_name"])
		assert card["name"] == "Sales Desk " + row["label"] and card["label"] == row["label"]
		assert card["module"] == "Sales Desk" and card["is_standard"] == card["is_public"] == 1
		assert card["type"] == "Document Type" and not card["show_percentage_stats"]
		doctype = card["document_type"]
		assert json.loads(card["dynamic_filters_json"]) == [[doctype, "company", "=", COMPANY]]
		filters = json.loads(card["filters_json"])
		assert all(f[0] == doctype and f[4] is False for f in filters)
		field = card.get("aggregate_function_based_on")
		cards[card["label"]] = (doctype, card["function"], field, [f[1:4] for f in filters])
	submitted = ["docstatus", "=", 1]
	assert cards == {
		"Sales This Month": (
			"Sales Invoice",
			"Sum",
			"base_grand_total",
			[submitted, ["posting_date", "Timespan", "this month"]],
		),
		"Sales Today": (
			"Sales Invoice",
			"Sum",
			"base_grand_total",
			[submitted, ["posting_date", "Timespan", "today"]],
		),
		"Unpaid Amount": (
			"Sales Invoice",
			"Sum",
			"outstanding_amount",
			[submitted, ["outstanding_amount", ">", 0]],
		),
		"Overdue Invoices": (
			"Sales Invoice",
			"Count",
			None,
			[submitted, ["status", "in", ["Overdue", "Overdue and Discounted"]]],
		),
	}


def test_the_weekly_sales_chart():
	assert list(HOME["charts"]) == [{"chart_name": "Sales Desk Weekly Sales", "label": "Weekly Sales"}]
	chart = load("dashboard_chart", "Sales Desk Weekly Sales")
	assert chart["name"] == chart["chart_name"] == "Sales Desk Weekly Sales"
	assert chart["module"] == "Sales Desk" and chart["is_standard"] == chart["is_public"] == 1
	assert (chart["document_type"], chart["chart_type"], chart["value_based_on"], chart["based_on"]) == (
		"Sales Invoice",
		"Sum",
		"base_grand_total",
		"posting_date",
	)
	assert (chart["time_interval"], chart["timeseries"], chart["type"]) == ("Weekly", 1, "Bar")
	assert json.loads(chart["filters_json"]) == [["Sales Invoice", "docstatus", "=", 1, False]]
	assert json.loads(chart["dynamic_filters_json"]) == [["Sales Invoice", "company", "=", COMPANY]]


def test_every_widget_is_laid_out_once():
	assert blocks(HOME, "shortcut", "shortcut_name") == [s["label"] for s in HOME["shortcuts"]]
	assert blocks(HOME, "number_card", "number_card_name") == [c["label"] for c in HOME["number_cards"]]
	assert blocks(HOME, "chart", "chart_name") == [c["label"] for c in HOME["charts"]]
	assert {b["type"] for b in BLOCKS} == {"header", "shortcut", "number_card", "chart"}


def test_every_card_and_chart_record_is_on_the_page():
	files = {path.stem for path in (MODULE / "number_card").iterdir()}
	assert files == {c["number_card_name"].lower().replace(" ", "_") for c in NUMBER_CARDS}
	assert [path.stem for path in (MODULE / "dashboard_chart").iterdir()] == ["sales_desk_weekly_sales"]


def test_every_text_is_translated():
	translated = {row[0] for row in csv.reader((APP / "translations" / "uk.csv").open(encoding="utf-8"))}
	headers = [re.sub(r"<[^>]+>", "", text) for text in blocks(HOME, "header", "text")]
	texts = [s["label"] for s in HOME["shortcuts"]] + [
		s["format"] for s in HOME["shortcuts"] if s.get("format")
	]
	texts += [c["label"] for c in HOME["number_cards"] + HOME["charts"]] + headers
	assert headers == ["Create", "Lists"]
	assert set(texts) <= translated
