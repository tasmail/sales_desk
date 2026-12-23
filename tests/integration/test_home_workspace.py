"""The stock Home workspace with the app's part on a site: every figure and counter equals the list it opens, the
chart reads data, and each user sees only what the user may read, without an error."""

import json

import frappe
import pytest
from frappe.client import get_count
from frappe.desk.desktop import get_desktop_page
from frappe.desk.doctype.dashboard_chart.dashboard_chart import get as get_chart
from frappe.desk.doctype.number_card.number_card import get_result

from sales_desk.home import ATTENTION, CHARTS, DAILY, NUMBER_CARDS, PART, SECTIONS
from tests.stock_workspace import shipped

SECTION_LABELS = [s["label"] for s in SECTIONS]
COMPANY = 'frappe.defaults.get_user_default("Company")'


def list_filters(record):
	"""The filters the browser sends for a card or chart, and puts on the list a card opens: the fixed ones and the
	user's default company."""
	filters = json.loads(record.filters_json or "[]")
	dynamic = json.loads(record.dynamic_filters_json or "[]")
	assert dynamic in ([], [[record.document_type, "company", "=", COMPANY]])
	company = frappe.defaults.get_user_default("Company")
	return filters + [[doctype, field, op, company] for doctype, field, op, _expression in dynamic]


def page():
	return get_desktop_page(json.dumps({"name": PART.workspace, "title": PART.workspace, "public": 1}))


def labels(widgets):
	return [widget.get("label") for widget in widgets["items"]]


def ours(widgets, rows):
	have = labels(widgets)
	return [row["label"] for row in rows if row["label"] in have]


def beside_stock(widgets, fieldname):
	"""The labels of the widgets but those only ERPNext ships on the page (ERPNext 16 has cards and charts of its own there)."""
	stock = {r["label"] for r in shipped(PART)[fieldname]} - {r["label"] for r in PART.tables[fieldname][1]}
	return [label for label in labels(widgets) if label not in stock]


def figures(visible):
	"""Each visible figure of the app's part: (shown value, sum over the list it opens)."""
	result = {}
	for row in NUMBER_CARDS:
		if row["label"] not in visible:
			continue
		card = frappe.get_doc("Number Card", row["number_card_name"])
		filters = list_filters(card)
		listed = frappe.get_list(
			card.document_type, filters=filters, fields=[card.aggregate_function_based_on]
		)
		total = sum(r[card.aggregate_function_based_on] or 0 for r in listed)
		result[row["label"]] = (get_result(card.as_dict(), filters), total)
	return result


def counts(visible):
	"""Each visible counter: (its count, the length of the list it opens)."""
	return {
		s["label"]: (
			get_count(s["link_to"], filters=json.loads(s["stats_filter"])),
			len(frappe.get_list(s["link_to"], filters=json.loads(s["stats_filter"]), limit_page_length=0)),
		)
		for s in ATTENTION
		if s["label"] in visible
	}


def assert_figures_and_counters_match_their_lists(result):
	for label, (value, listed) in figures(labels(result["number_cards"])).items():
		assert value == pytest.approx(listed), label
	for label, (count, listed) in counts(labels(result["shortcuts"])).items():
		assert count == listed, label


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


def test_the_administrator_sees_the_whole_page_the_stock_part_included():
	result = page()
	home = frappe.get_doc("Workspace", PART.workspace)
	assert labels(result["shortcuts"]) == [s.label for s in home.shortcuts]
	assert ours(result["shortcuts"], PART.shortcuts) == [s["label"] for s in PART.shortcuts]
	# as a set: the layout orders the cards, and the row ERPNext 16 ships itself keeps its own place in the table
	assert set(beside_stock(result["number_cards"], "number_cards")) == {c["label"] for c in NUMBER_CARDS}
	assert beside_stock(result["charts"], "charts") == [c["label"] for c in CHARTS]
	stock = [s["label"] for s in shipped(PART)["shortcuts"]]
	assert [label for label in labels(result["shortcuts"]) if label in stock] == stock
	# the stock link cards (the Home of ERPNext 16 ships none)
	assert bool(result["cards"]["items"]) == bool(shipped(PART)["links"])
	assert_figures_and_counters_match_their_lists(result)


def test_the_chart_reads_the_monthly_sales():
	chart = frappe.get_doc("Dashboard Chart", CHARTS[0]["chart_name"])
	assert (chart.document_type, chart.time_interval, chart.timeseries) == ("Sales Invoice", "Monthly", 1)
	data = get_chart(chart_name=chart.name, filters=list_filters(chart), refresh=1)
	assert data["datasets"][0]["values"]


def test_a_sales_user_sees_orders_and_stock_but_no_money():
	# A Sales User reads sales orders and bins, but no invoices, payments, purchase orders or material requests.
	login("sd-start-sales@example.com", "Sales User")
	result = page()
	assert ours(result["shortcuts"], PART.shortcuts) == ["New Order", "Customer orders", *SECTION_LABELS]
	assert beside_stock(result["number_cards"], "number_cards") == ["Total Stock Value"]
	assert not beside_stock(result["charts"], "charts")
	assert_figures_and_counters_match_their_lists(result)


def test_a_stock_user_sees_the_orders_both_ways_and_the_purchase_requests():
	login("sd-start-stock@example.com", "Stock User")
	result = page()
	assert ours(result["shortcuts"], PART.shortcuts) == [
		"New Order",
		"Order from Supplier",
		"Customer orders",
		"Orders to suppliers",
		"Purchase requests",
		*SECTION_LABELS,
	]
	assert beside_stock(result["number_cards"], "number_cards") == ["Total Stock Value"]
	assert not beside_stock(result["charts"], "charts")
	assert_figures_and_counters_match_their_lists(result)


def test_an_accounts_user_sees_the_money():
	login("sd-start-accounts@example.com", "Accounts User")
	result = page()
	daily = [s["label"] for s in DAILY]
	assert ours(result["shortcuts"], DAILY) == [label for label in daily if label != "Order from Supplier"]
	assert beside_stock(result["number_cards"], "number_cards") == [c["label"] for c in NUMBER_CARDS[:5]]
	assert beside_stock(result["charts"], "charts") == [c["label"] for c in CHARTS]
	assert_figures_and_counters_match_their_lists(result)


def test_a_user_with_none_of_these_rights_gets_nothing_of_the_part_but_the_section_links():
	login("sd-start-none@example.com", "Projects User")
	try:
		result = page()
	except frappe.PermissionError:
		return  # the page itself is not open to the user
	assert ours(result["shortcuts"], PART.shortcuts) == SECTION_LABELS  # a URL shortcut is shown to everyone
	assert not beside_stock(result["number_cards"], "number_cards")
	assert not beside_stock(result["charts"], "charts")
