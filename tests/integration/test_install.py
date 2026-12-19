import frappe


def test_the_app_is_installed():
	assert "sales_desk" in frappe.get_installed_apps()
	assert frappe.db.exists("Module Def", "Sales Desk")
