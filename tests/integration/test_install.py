import frappe
import pytest

from sales_desk.patches import add_sales_list_filters
from sales_desk.settings import (
	LIST_SETTINGS,
	MODULE,
	SALES_LIST_SETTINGS,
	STOCK_WORKSPACE,
	STOCK_WORKSPACE_ROLE,
)
from sales_desk.setup import install


def roles(workspace):
	return [row.role for row in frappe.get_doc("Workspace", workspace).roles]


def ours(doctype, prop):
	return frappe.get_all(
		"Property Setter", filters={"doc_type": doctype, "property": prop, "module": MODULE}
	)


def test_the_app_is_installed():
	assert "sales_desk" in frappe.get_installed_apps()
	assert frappe.db.exists("Module Def", "Sales Desk")


def test_the_home_and_its_child_page_exist_and_the_stock_one_is_for_the_role_only():
	home = frappe.get_doc("Workspace", "Sales Desk")
	child = frappe.get_doc("Workspace", "Reference and Reports")
	for workspace in (home, child):
		assert workspace.module == "Selling" and workspace.public == 1 and not workspace.roles
	assert child.parent_page == "Sales Desk" and not home.links
	assert [link.label for link in child.links if link.type == "Card Break"] == [
		"Documents",
		"Goods",
		"Reports",
		"Settings",
	]
	for link in child.links:
		if link.type == "Link":
			assert frappe.db.exists(link.link_type, link.link_to), link.link_to
	for shortcut in home.shortcuts:
		assert frappe.db.exists("DocType", shortcut.link_to), shortcut.link_to
	assert roles(STOCK_WORKSPACE) == [STOCK_WORKSPACE_ROLE]


def test_the_stock_workspace_is_shown_again_and_its_own_roles_stay():
	install.restore_stock_workspace()
	assert roles(STOCK_WORKSPACE) == []
	install.hide_stock_workspace()
	assert roles(STOCK_WORKSPACE) == [STOCK_WORKSPACE_ROLE]

	workspace = frappe.get_doc("Workspace", STOCK_WORKSPACE)
	workspace.roles = []
	workspace.append("roles", {"role": "Sales User"})
	workspace.save()
	install.hide_stock_workspace()
	install.restore_stock_workspace()
	assert roles(STOCK_WORKSPACE) == ["Sales User"]


def test_the_list_settings_are_applied():
	for setting in LIST_SETTINGS:
		assert frappe.get_meta(setting.doctype).get_field(setting.fieldname).get(setting.property) == 1
		assert ours(setting.doctype, setting.property)


def test_a_migrate_does_not_bring_back_a_reset_setting():
	frappe.db.delete("Property Setter", {"doc_type": "Payment Entry", "module": MODULE})
	assert not frappe.get_hooks("after_migrate", app_name="sales_desk")
	assert not ours("Payment Entry", "in_list_view")


def test_a_site_setting_is_not_overwritten():
	frappe.db.delete("Property Setter", {"doc_type": "Payment Entry", "field_name": "paid_to"})
	frappe.make_property_setter(
		{"doctype": "Payment Entry", "fieldname": "paid_to", "property": "in_list_view", "value": "0"},
		is_system_generated=False,
	)
	install.apply_settings()
	frappe.clear_cache(doctype="Payment Entry")
	assert frappe.get_meta("Payment Entry").get_field("paid_to").in_list_view == 0


@pytest.fixture
def print_formats(monkeypatch):
	"""Stand-ins for the formats of `ua_documents`, which is not installed here."""
	monkeypatch.setattr(frappe, "get_installed_apps", lambda *a, **k: ["frappe", "erpnext", "ua_documents"])
	for doctype, name in (
		("Sales Invoice", "UA Payment Invoice"),
		("Sales Order", "UA Payment Invoice for Order"),
	):
		frappe.get_doc(
			{
				"doctype": "Print Format",
				"name": name,
				"doc_type": doctype,
				"standard": "No",
				"print_format_type": "Jinja",
			}
		).insert()


def test_the_print_formats_become_the_default_only_where_the_site_has_none(print_formats):
	frappe.make_property_setter(
		{
			"doctype": "Sales Order",
			"doctype_or_field": "DocType",
			"property": "default_print_format",
			"value": "Standard",
		},
		is_system_generated=False,
	)
	install.apply_settings()
	for doctype in ("Sales Invoice", "Sales Order", "Delivery Note"):
		frappe.clear_cache(doctype=doctype)
	assert frappe.get_meta("Sales Invoice").default_print_format == "UA Payment Invoice"
	assert frappe.get_meta("Sales Order").default_print_format == "Standard"
	assert not frappe.get_meta("Delivery Note").default_print_format  # its format does not exist here
	assert ours("Sales Invoice", "default_print_format") and not ours("Sales Order", "default_print_format")


def test_the_patch_adds_only_the_missing_sales_list_filters():
	# A site installed before the filters, with its own choice for one of them and a reset Payment Entry setting.
	frappe.db.delete("Property Setter", {"module": MODULE})
	frappe.make_property_setter(
		{"doctype": "Sales Invoice", "fieldname": "due_date", "property": "in_standard_filter", "value": "0"},
		is_system_generated=False,
	)
	add_sales_list_filters.execute()
	add_sales_list_filters.execute()  # idempotent: nothing is added twice
	made = frappe.get_all("Property Setter", filters={"module": MODULE}, pluck="field_name")
	assert sorted(made) == sorted(
		s.fieldname for s in SALES_LIST_SETTINGS if s.fieldname != "due_date" or s.doctype != "Sales Invoice"
	)
	frappe.clear_cache(doctype="Sales Invoice")
	assert frappe.get_meta("Sales Invoice").get_field("due_date").in_standard_filter == 0
