import json

import frappe
import pytest

from sales_desk.patches import add_sales_list_filters, move_home_to_selling
from sales_desk.selling import BLOCKS, TABLES, WORKSPACE
from sales_desk.settings import LIST_SETTINGS, MODULE, SALES_LIST_SETTINGS, wanted
from sales_desk.setup import install
from tests.stock_selling import assert_stock_intact, shipped


def roles(workspace):
	return [row.role for row in frappe.get_doc("Workspace", workspace).roles]


def ours(doctype, prop):
	return frappe.get_all(
		"Property Setter", filters={"doc_type": doctype, "property": prop, "module": MODULE}
	)


def state():
	"""The stock workspace as stored: its content, its child rows and `modified`."""
	doc = frappe.get_doc("Workspace", WORKSPACE)
	rows = {f: [r.as_dict() for r in doc.get(f)] for f in TABLES}
	return doc.content, rows, doc.modified


def assert_the_apps_part_is_on_top_once():
	doc = frappe.get_doc("Workspace", WORKSPACE)
	assert json.loads(doc.content)[: len(BLOCKS)] == list(BLOCKS)
	for fieldname, (_doctype, rows, key) in TABLES.items():
		have = [row.get(key) for row in doc.get(fieldname)]
		for row in rows:
			assert have.count(row[key]) == 1, row[key]
			target = {"shortcuts": "DocType", "number_cards": "Number Card", "charts": "Dashboard Chart"}[
				fieldname
			]
			assert frappe.db.exists(target, row.get("link_to") or row[key]), row[key]


def test_the_app_is_installed():
	assert "sales_desk" in frappe.get_installed_apps()
	assert frappe.db.exists("Module Def", "Sales Desk")


def test_there_is_one_sales_page_the_stock_one_with_the_apps_part_on_top_for_everyone():
	for name in move_home_to_selling.OLD_PAGES:
		assert not frappe.db.exists("Workspace", name), name
	assert not frappe.db.exists("Number Card", move_home_to_selling.OLD_CARD)
	assert roles(WORKSPACE) == []
	assert_the_apps_part_is_on_top_once()


def test_nothing_of_the_stock_workspace_is_lost():
	assert_stock_intact()


def test_the_apps_labels_are_not_stock_labels():
	# A block finds its widget by label: the app's must never point at a stock row, or lose one.
	stock = shipped()
	for fieldname, (_doctype, rows, _key) in TABLES.items():
		assert not {r["label"] for r in rows} & {r["label"] for r in stock[fieldname]}, fieldname


def test_a_second_run_changes_nothing():
	before = state()
	install.after_migrate()
	assert state() == before
	assert frappe.get_doc("Workspace", WORKSPACE).modified == before[2]


def test_a_block_and_row_the_site_owner_removed_stay_removed():
	content = [
		b
		for b in json.loads(frappe.db.get_value("Workspace", WORKSPACE, "content"))
		if b["id"] != "sd-chart-0"
	]
	frappe.db.set_value("Workspace", WORKSPACE, "content", json.dumps(content), update_modified=False)
	frappe.db.delete("Workspace Chart", {"parent": WORKSPACE, "chart_name": "Sales Desk Weekly Sales"})
	before = state()
	install.after_migrate()
	assert state() == before
	assert_stock_intact()


def test_a_page_replaced_by_erpnext_gets_the_set_again_with_the_migrate():
	# An ERPNext update re-imports the stock record: none of the app's rows and blocks is left.
	install.shrink_stock_workspace()
	install.after_migrate()
	assert_the_apps_part_is_on_top_once()
	assert_stock_intact()


def test_the_uninstall_step_leaves_exactly_the_stock_workspace():
	install.shrink_stock_workspace()
	assert_stock_intact(exact=True)
	install.extend_stock_workspace()
	assert_the_apps_part_is_on_top_once()
	assert_stock_intact()


def old_site(stock_roles):
	"""A site installed before: the app's own pages and card, and roles on the stock workspace."""
	install.shrink_stock_workspace()
	for name, parent in (("Sales Desk", ""), ("Reference and Reports", "Sales Desk")):
		frappe.get_doc(
			{
				"doctype": "Workspace",
				"name": name,
				"label": name,
				"title": name,
				"module": "Selling",
				"public": 1,
			}
			| {"parent_page": parent, "content": "[]"}
		).db_insert()
	card = frappe.get_doc("Number Card", "Sales Desk Sales Today").as_dict()
	frappe.get_doc(card | {"name": move_home_to_selling.OLD_CARD, "label": "Orders to Deliver"}).db_insert()
	for idx, role in enumerate(stock_roles, 1):
		frappe.get_doc(
			{"doctype": "Has Role", "parenttype": "Workspace", "parentfield": "roles", "parent": WORKSPACE}
			| {"role": role, "idx": idx}
		).db_insert()


def test_the_patch_moves_an_old_site_to_the_stock_workspace():
	old_site(["System Manager"])
	move_home_to_selling.execute()
	move_home_to_selling.execute()  # idempotent
	test_there_is_one_sales_page_the_stock_one_with_the_apps_part_on_top_for_everyone()
	assert_stock_intact()


def test_the_patch_keeps_the_sites_own_roles_on_the_stock_workspace():
	old_site(["System Manager", "Sales User"])
	move_home_to_selling.execute()
	assert roles(WORKSPACE) == ["System Manager", "Sales User"]
	assert_the_apps_part_is_on_top_once()


def test_the_list_settings_are_applied():
	for setting in LIST_SETTINGS:
		assert frappe.get_meta(setting.doctype).get_field(setting.fieldname).get(setting.property) == 1
		assert ours(setting.doctype, setting.property)


def test_a_migrate_does_not_bring_back_a_reset_setting():
	frappe.db.delete("Property Setter", {"doc_type": "Payment Entry", "module": MODULE})
	install.after_migrate()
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
def print_formats():
	"""Stand-ins for the formats of `ua_documents`, which is not installed here."""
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
	# ERPNext 16 sets a default format of its own for the sales documents of every site; ERPNext 15 sets none.
	had = frappe.get_meta("Sales Invoice").default_print_format
	frappe.make_property_setter(
		{
			"doctype": "Sales Order",
			"doctype_or_field": "DocType",
			"property": "default_print_format",
			"value": "Standard",
		},
		is_system_generated=False,
	)
	# The settings of a site that has `ua_documents`. The list of installed apps is not replaced: Frappe 16 loads the
	# hooks of every app in it.
	enabled = set(frappe.get_all("Print Format", filters={"disabled": 0}, pluck="name"))
	install.apply_settings(wanted([*frappe.get_installed_apps(), "ua_documents"], enabled))
	for doctype in ("Sales Invoice", "Sales Order", "Delivery Note"):
		frappe.clear_cache(doctype=doctype)
	assert frappe.get_meta("Sales Invoice").default_print_format == (had or "UA Payment Invoice")
	assert frappe.get_meta("Sales Order").default_print_format == "Standard"
	assert not ours("Delivery Note", "default_print_format")  # its format does not exist here
	assert bool(ours("Sales Invoice", "default_print_format")) == (not had)
	assert not ours("Sales Order", "default_print_format")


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
