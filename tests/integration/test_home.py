"""The stock Selling workspace with the app's part on a site: the cards, chart and counters read real data, and a user
sees only what the user may read, without an error."""

import json

import frappe
import pytest
from frappe.client import get_count
from frappe.desk.desktop import get_desktop_page
from frappe.desk.doctype.dashboard_chart.dashboard_chart import get as get_chart
from frappe.desk.doctype.number_card.number_card import get_result

from sales_desk.selling import CHARTS, NUMBER_CARDS, PART, SHORTCUTS, WORKSPACE
from tests.stock_workspace import shipped

try:
	from frappe.desk.desktop import get_workspace_sidebar_items  # Frappe 15
except ImportError:
	# Frappe 16 renamed it and keeps its answer for the request; the tests are one long request, so they call the plain function
	from frappe.desk.desktop import get_workspaces

	get_workspace_sidebar_items = get_workspaces.__wrapped__

HOME = WORKSPACE
OURS = [s["label"] for s in SHORTCUTS]
OUR_CARDS = [c["label"] for c in NUMBER_CARDS]
OLD_PAGES = ("Sales Desk", "Reference and Reports")


def card_filters(card):
	"""The filters the browser sends: the fixed ones and the user's default company."""
	dynamic = json.loads(card.dynamic_filters_json)
	assert dynamic == [[card.document_type, "company", "=", 'frappe.defaults.get_user_default("Company")']]
	company = frappe.defaults.get_user_default("Company")
	return json.loads(card.filters_json) + [[card.document_type, "company", "=", company]]


def page():
	return get_desktop_page(json.dumps({"name": HOME, "title": HOME, "public": 1}))


def labels(widgets):
	return [widget.get("label") for widget in widgets["items"]]


def our_labels(widgets):
	return [label for label in labels(widgets) if label in OURS]


def test_the_cards_and_the_chart_are_installed_and_read_data():
	for row in NUMBER_CARDS:
		card = frappe.get_doc("Number Card", row["number_card_name"])
		assert card.module == "Sales Desk" and card.is_standard
		assert isinstance(get_result(card.as_dict(), card_filters(card)), float)
	chart = frappe.get_doc("Dashboard Chart", CHARTS[0]["chart_name"])
	assert chart.module == "Sales Desk" and chart.is_standard
	data = get_chart(chart_name=chart.name, filters=card_filters(chart), refresh=1)
	assert data["datasets"][0]["values"]


def test_every_list_counter_reads_its_list():
	# Only the app's: the stock counters are expressions the browser evaluates, not JSON.
	for shortcut in SHORTCUTS:
		if shortcut.get("stats_filter"):
			assert get_count(shortcut["link_to"], filters=json.loads(shortcut["stats_filter"])) >= 0


def login(email, role):
	frappe.get_doc(
		{
			"doctype": "User",
			"email": email,
			"first_name": "SD",
			"send_welcome_email": 0,
			"roles": [{"role": role}],
		}
	).insert()
	frappe.set_user(email)
	return [p["name"] for p in get_workspace_sidebar_items()["pages"]]


def test_a_user_who_reads_nothing_of_selling_gets_nothing_of_the_page():
	sidebar = login("sd-home-projects@example.com", "Projects User")
	if HOME in sidebar:  # Frappe 16 lists a workspace without roles for every user: the page opens empty
		result = page()
		assert not any(result[kind]["items"] for kind in ("shortcuts", "number_cards", "charts", "cards"))
	else:
		with pytest.raises(frappe.PermissionError):
			page()


def test_a_sales_user_gets_one_sales_page():
	sidebar = login("sd-home-sales@example.com", "Sales User")
	assert HOME in sidebar and not set(OLD_PAGES) & set(sidebar)
	# A Sales User reads no sales invoices.
	assert our_labels(page()["shortcuts"]) == [s for s in OURS if s not in ("New Invoice", "Invoices")]


def test_a_user_sees_only_what_the_user_may_read():
	# A Stock User reads orders, delivery notes, customers and items, but no invoices and no quotations.
	sidebar = login("sd-home-stock@example.com", "Stock User")
	assert HOME in sidebar and not set(OLD_PAGES) & set(sidebar)
	result = page()
	assert our_labels(result["shortcuts"]) == [
		"New Order",
		"New Customer",
		"Orders",
		"Delivery notes",
		"Customers",
		"Goods",
	]
	assert not set(OUR_CARDS) & set(labels(result["number_cards"]))  # the app's cards count sales invoices
	for shortcut in SHORTCUTS:
		if shortcut.get("stats_filter") and shortcut["label"] in labels(result["shortcuts"]):
			assert get_count(shortcut["link_to"], filters=json.loads(shortcut["stats_filter"])) >= 0


def test_the_administrator_sees_the_whole_page_the_stock_part_included():
	result = page()
	home = frappe.get_doc("Workspace", HOME)
	assert labels(result["shortcuts"]) == [s.label for s in home.shortcuts]
	assert labels(result["number_cards"]) == [c.label for c in home.number_cards]
	assert [label for label in labels(result["number_cards"]) if label in OUR_CARDS] == OUR_CARDS
	assert labels(result["charts"]) == [c.label for c in home.charts]
	stock_charts = {c["label"] for c in shipped(PART)["charts"]}
	assert stock_charts and {"Weekly Sales", *stock_charts} <= set(labels(result["charts"]))
	assert result["cards"]["items"]  # the stock link cards
