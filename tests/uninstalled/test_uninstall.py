"""Run after `bench uninstall-app sales_desk`: nothing of the app is left (cards, chart, settings) and the stock
Selling workspace is exactly as ERPNext ships it."""

import frappe

from sales_desk.patches.move_home_to_selling import OLD_PAGES
from sales_desk.settings import MODULE
from tests.stock_selling import assert_stock_intact


def test_the_cards_chart_and_settings_are_gone():
	assert "sales_desk" not in frappe.get_installed_apps()
	for doctype in ("Workspace", "Number Card", "Dashboard Chart", "Property Setter"):
		assert not frappe.get_all(doctype, filters={"module": MODULE}), doctype
	for name in OLD_PAGES:
		assert not frappe.db.exists("Workspace", name), name
	assert not frappe.db.exists("Module Def", MODULE)


def test_the_stock_workspace_is_exactly_as_shipped():
	assert_stock_intact(exact=True)
