"""The Sales home page on a site: its cards, chart and counters read real data, and a user sees only what the user may
read, without an error."""

import json

import frappe
import pytest
from frappe.client import get_count
from frappe.desk.desktop import get_desktop_page, get_workspace_sidebar_items
from frappe.desk.doctype.dashboard_chart.dashboard_chart import get as get_chart
from frappe.desk.doctype.number_card.number_card import get_result

HOME = "Sales Desk"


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


def test_the_cards_and_the_chart_are_installed_and_read_data():
	home = frappe.get_doc("Workspace", HOME)
	assert home.number_cards and home.charts
	for row in home.number_cards:
		card = frappe.get_doc("Number Card", row.number_card_name)
		assert card.module == "Sales Desk" and card.is_standard
		assert isinstance(get_result(card.as_dict(), card_filters(card)), float)
	chart = frappe.get_doc("Dashboard Chart", home.charts[0].chart_name)
	assert chart.module == "Sales Desk" and chart.is_standard
	data = get_chart(chart_name=chart.name, filters=card_filters(chart), refresh=1)
	assert data["datasets"][0]["values"]


def test_every_list_counter_reads_its_list():
	for shortcut in frappe.get_doc("Workspace", HOME).shortcuts:
		if shortcut.stats_filter:
			assert get_count(shortcut.link_to, filters=json.loads(shortcut.stats_filter)) >= 0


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


def test_a_user_who_reads_nothing_of_selling_does_not_get_the_pages():
	sidebar = login("sd-home-projects@example.com", "Projects User")
	assert "Sales Desk" not in sidebar and "Reference and Reports" not in sidebar
	with pytest.raises(frappe.PermissionError):
		page()


def test_a_sales_user_gets_the_pages():
	sidebar = login("sd-home-sales@example.com", "Sales User")
	assert "Sales Desk" in sidebar and "Reference and Reports" in sidebar
	assert labels(page()["shortcuts"])


def test_a_user_sees_only_what_the_user_may_read():
	# A Stock User reads orders, delivery notes, customers and items, but no invoices and no quotations.
	sidebar = login("sd-home-stock@example.com", "Stock User")
	assert "Sales Desk" in sidebar and "Reference and Reports" in sidebar
	result = page()
	assert labels(result["shortcuts"]) == [
		"New Order",
		"New Customer",
		"Orders",
		"Delivery notes",
		"Customers",
		"Goods",
	]
	assert labels(result["number_cards"]) == ["Orders to Deliver"]
	assert not result["charts"]["items"]
	card = frappe.get_doc("Number Card", "Sales Desk Orders to Deliver")
	assert get_result(card.as_dict(), card_filters(card)) >= 0
	for shortcut in frappe.get_doc("Workspace", HOME).shortcuts:
		if shortcut.stats_filter and shortcut.label in labels(result["shortcuts"]):
			assert get_count(shortcut.link_to, filters=json.loads(shortcut.stats_filter)) >= 0


def test_the_administrator_sees_the_whole_page():
	result = page()
	home = frappe.get_doc("Workspace", HOME)
	assert labels(result["shortcuts"]) == [s.label for s in home.shortcuts]
	assert labels(result["number_cards"]) == [c.label for c in home.number_cards]
	assert labels(result["charts"]) == ["Weekly Sales"]
	assert not result["cards"]["items"]
