"""The Sales home page and its child page: shortcuts, number cards and the chart agree with the layout and link only
to stock ERPNext; the reference links live on the child page."""

import csv
import json
import re
from pathlib import Path

import sales_desk
from sales_desk.settings import WORKSPACES

APP = Path(sales_desk.__file__).parent
MODULE = APP / "sales_desk"
COMPANY = 'frappe.defaults.get_user_default("Company")'


def load(kind, name):
	slug = name.lower().replace(" ", "_")
	return json.loads((MODULE / kind / slug / f"{slug}.json").read_text(encoding="utf-8"))


HOME = load("workspace", "Sales Desk")
CHILD = load("workspace", "Reference and Reports")


def blocks(workspace, kind, key):
	return [block["data"][key] for block in json.loads(workspace["content"]) if block["type"] == kind]


def groups(workspace):
	result, current = {}, None
	for link in workspace["links"]:
		if link["type"] == "Card Break":
			current = result.setdefault(link["label"], [])
		else:
			current.append((link["link_to"], link["link_type"]))
	return result


def test_both_pages_are_public_and_ours_and_the_child_is_under_the_home():
	assert HOME["name"] == HOME["label"] == HOME["title"] == "Sales Desk"
	assert HOME["sequence_id"] < 6  # just above the stock Selling workspace
	assert CHILD["name"] == CHILD["label"] == CHILD["title"] == "Reference and Reports"
	assert CHILD["parent_page"] == "Sales Desk" and not HOME["parent_page"]
	for page in (HOME, CHILD):
		# A page of a module without a DocType is shown to Workspace Managers only, so the pages are in Selling.
		assert page["module"] == "Selling" and page["public"] == 1 and page["roles"] == []
	assert WORKSPACES == (CHILD["name"], HOME["name"])  # removed by name on uninstall, the child first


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
		"Orders to Deliver": (
			"Sales Order",
			"Count",
			None,
			[submitted, ["status", "in", ["To Deliver and Bill", "To Deliver"]]],
		),
		"Overdue Invoices": (
			"Sales Invoice",
			"Count",
			None,
			[submitted, ["status", "in", ["Overdue", "Overdue and Discounted"]]],
		),
	}


def test_the_weekly_sales_chart():
	assert HOME["charts"] == [{"chart_name": "Sales Desk Weekly Sales", "label": "Weekly Sales"}]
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
	assert not HOME["links"] and not blocks(HOME, "card", "card_name")
	assert blocks(CHILD, "card", "card_name") == list(groups(CHILD))
	assert not CHILD["shortcuts"] and not CHILD["number_cards"] and not CHILD["charts"]


def test_the_child_page_holds_the_reference_links():
	assert groups(CHILD) == {
		"Documents": [
			("Customer", "DocType"),
			("Quotation", "DocType"),
			("Sales Order", "DocType"),
			("Delivery Note", "DocType"),
			("Sales Invoice", "DocType"),
		],
		"Goods": [("Item", "DocType"), ("Price List", "DocType"), ("Pricing Rule", "DocType")],
		"Reports": [
			("Sales Analytics", "Report"),
			("Sales Register", "Report"),
			("Accounts Receivable", "Report"),
			("Accounts Receivable Summary", "Report"),
			("Gross Profit", "Report"),
		],
		"Settings": [
			("Customer Group", "DocType"),
			("Territory", "DocType"),
			("Sales Person", "DocType"),
			("Selling Settings", "DocType"),
		],
	}
	for link in CHILD["links"]:
		if link["type"] == "Card Break":
			assert link["link_count"] == len(groups(CHILD)[link["label"]])
		else:
			assert link["is_query_report"] == (link["link_type"] == "Report")


def test_every_text_of_the_home_page_is_translated():
	translated = {row[0] for row in csv.reader((APP / "translations" / "uk.csv").open(encoding="utf-8"))}
	headers = [re.sub(r"<[^>]+>", "", text) for text in blocks(HOME, "header", "text")]
	texts = [s["label"] for s in HOME["shortcuts"]] + [
		s["format"] for s in HOME["shortcuts"] if s.get("format")
	]
	texts += [c["label"] for c in HOME["number_cards"] + HOME["charts"]] + headers + [CHILD["title"]]
	assert headers == ["Create", "Lists"]
	assert set(texts) <= translated
