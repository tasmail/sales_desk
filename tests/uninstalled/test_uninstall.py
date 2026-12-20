"""Run after `bench uninstall-app sales_desk`: nothing of the app is left and the stock workspace is back for everyone."""

import frappe

from sales_desk.settings import MODULE, STOCK_WORKSPACE


def test_the_workspace_and_the_settings_are_gone():
	assert "sales_desk" not in frappe.get_installed_apps()
	assert not frappe.db.exists("Workspace", "Sales Desk")
	assert not frappe.get_all("Property Setter", filters={"module": MODULE})
	assert not frappe.db.exists("Module Def", MODULE)


def test_the_stock_workspace_is_shown_to_everyone_again():
	assert not frappe.get_doc("Workspace", STOCK_WORKSPACE).roles

