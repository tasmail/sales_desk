import json

import frappe
import pytest

from sales_desk.patches import (
	add_sales_list_filters,
	drop_home_repeats,
	fit_frappe_16_desk,
	move_home_to_selling,
	open_home_after_login,
)
from sales_desk.selling import PART as SELLING
from sales_desk.selling import WORKSPACE
from sales_desk.settings import LIST_SETTINGS, MODULE, SALES_LIST_SETTINGS, item_list_settings, wanted
from sales_desk.setup import install
from sales_desk.setup.install import PARTS
from sales_desk.workspace import shown
from tests.stock_workspace import assert_stock_intact, shipped

parts = pytest.mark.parametrize("part", PARTS, ids=lambda part: part.workspace)
TARGETS = {"shortcuts": "DocType", "number_cards": "Number Card", "charts": "Dashboard Chart"}


def roles(workspace):
	return [row.role for row in frappe.get_doc("Workspace", workspace).roles]


def ours(doctype, prop):
	return frappe.get_all(
		"Property Setter", filters={"doc_type": doctype, "property": prop, "module": MODULE}
	)


def state():
	"""The stock workspaces as stored: their content, their child rows and `modified`."""
	docs = [frappe.get_doc("Workspace", part.workspace) for part in PARTS]
	return [
		(doc.content, {f: [r.as_dict() for r in doc.get(f)] for f in TARGETS}, doc.modified) for doc in docs
	]


def apps_blocks(part):
	"""The app's blocks but those of a widget the stock page shows itself (the stock value card of Home in ERPNext 16)."""
	stock = [shown(b) for b in json.loads(shipped(part)["content"])]
	return [b for b in part.blocks if shown(b) not in stock]


def assert_the_apps_part_is_on_top_once(part):
	doc = frappe.get_doc("Workspace", part.workspace)
	content = json.loads(doc.content)
	assert content[: len(apps_blocks(part))] == apps_blocks(part)
	stock = [shown(b) for b in content if b.get("id") not in part.block_ids]
	assert not [b for b in content if b.get("id") in part.block_ids and shown(b) in stock]  # no widget twice
	for fieldname, (_doctype, rows, key) in part.tables.items():
		have = [row.get(key) for row in doc.get(fieldname)]
		for row in rows:
			assert have.count(row[key]) == 1, row[key]
			assert frappe.db.exists(TARGETS[fieldname], row.get("link_to") or row[key]), row[key]


def test_the_app_is_installed():
	assert "sales_desk" in frappe.get_installed_apps()
	assert frappe.db.exists("Module Def", "Sales Desk")


def test_there_is_one_sales_page_the_stock_one_with_the_apps_part_on_top_for_everyone():
	for name in move_home_to_selling.OLD_PAGES:
		assert not frappe.db.exists("Workspace", name), name
	assert not frappe.db.exists("Number Card", move_home_to_selling.OLD_CARD)
	assert roles(WORKSPACE) == []
	assert_the_apps_part_is_on_top_once(SELLING)


@parts
def test_the_apps_part_is_on_top_once_and_nothing_stock_is_lost(part):
	assert_the_apps_part_is_on_top_once(part)
	assert_stock_intact(part)


@parts
def test_the_apps_labels_are_not_stock_labels(part):
	# A block finds its widget by label: the app's must never point at another stock row, or lose one. The same record
	# under the same label is the one row both use (the stock value card of Home in ERPNext 16).
	stock = shipped(part)
	for fieldname, (_doctype, rows, key) in part.tables.items():
		theirs = {r["label"]: r.get(key) for r in stock[fieldname]}
		assert not [r for r in rows if theirs.get(r["label"], r[key]) != r[key]], fieldname


def test_a_second_run_changes_nothing():
	before = state()
	install.after_migrate()
	install.after_install()
	assert state() == before


@parts
def test_a_block_and_row_the_site_owner_removed_stay_removed(part):
	chart = next(b for b in part.blocks if b["type"] == "chart")
	content = json.loads(frappe.db.get_value("Workspace", part.workspace, "content"))
	content = [b for b in content if b["id"] != chart["id"]]
	frappe.db.set_value("Workspace", part.workspace, "content", json.dumps(content), update_modified=False)
	frappe.db.delete(
		"Workspace Chart", {"parent": part.workspace, "chart_name": part.charts[0]["chart_name"]}
	)
	before = state()
	install.after_migrate()
	assert state() == before
	assert_stock_intact(part)


@parts
def test_a_page_replaced_by_erpnext_gets_the_set_again_with_the_migrate(part):
	# An ERPNext update re-imports the stock record: none of the app's rows and blocks is left.
	install.shrink_stock_workspace(part)
	install.after_migrate()
	assert_the_apps_part_is_on_top_once(part)
	assert_stock_intact(part)


def test_the_uninstall_step_leaves_exactly_the_stock_workspaces():
	install.before_uninstall()
	for part in PARTS:
		assert_stock_intact(part, exact=True)
	install.extend_stock_workspaces()
	for part in PARTS:
		assert_the_apps_part_is_on_top_once(part)
		assert_stock_intact(part)


def test_the_patch_takes_the_repeated_stock_blocks_off_an_earlier_home_but_not_a_changed_one():
	# an earlier site has the app's part and the whole stock page; the owner made one of the repeated cards wider
	part = PARTS[1]
	replaced = [block for block, _ours in part.replaced if block in json.loads(shipped(part)["content"])]
	assert len(replaced) == (len(part.replaced) if int(frappe.__version__.split(".")[0]) >= 16 else 0)
	stock = json.loads(shipped(part)["content"])
	wider = [{**b, "data": {**b["data"], "col": 6}} if b in replaced[:1] else b for b in stock]
	content = json.dumps([*apps_blocks(part), *wider])
	frappe.db.set_value("Workspace", part.workspace, "content", content, update_modified=False)
	drop_home_repeats.execute()
	expected = [*apps_blocks(part), *(b for b in wider if b not in replaced[1:])]
	assert json.loads(frappe.db.get_value("Workspace", part.workspace, "content")) == expected
	drop_home_repeats.execute()
	assert json.loads(frappe.db.get_value("Workspace", part.workspace, "content")) == expected


def test_a_site_owners_row_and_block_stay_with_the_uninstall_step():
	# The owner put the stock "Item" shortcut and a block of it on the Home page with the app's part.
	part = PARTS[1]
	doc = frappe.get_doc("Workspace", part.workspace)
	owner_block = {"id": "owner-1", "type": "shortcut", "data": {"shortcut_name": "Owner Items", "col": 3}}
	frappe.get_doc(
		{"doctype": "Workspace Shortcut", "parenttype": "Workspace", "parentfield": "shortcuts"}
		| {"parent": part.workspace, "idx": 99, "type": "DocType", "link_to": "Item", "label": "Owner Items"}
	).db_insert()
	content = json.loads(doc.content) + [owner_block]
	frappe.db.set_value("Workspace", part.workspace, "content", json.dumps(content), update_modified=False)
	install.shrink_stock_workspace(part)
	doc = frappe.get_doc("Workspace", part.workspace)
	assert json.loads(doc.content) == json.loads(shipped(part)["content"]) + [owner_block]
	assert "Owner Items" in [row.label for row in doc.shortcuts]


def old_site(stock_roles):
	"""A site installed before: the app's own pages and card, and roles on the stock workspace."""
	install.shrink_stock_workspace(SELLING)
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
	assert_stock_intact(SELLING)


def test_the_patch_keeps_the_sites_own_roles_on_the_stock_workspace():
	old_site(["System Manager", "Sales User"])
	move_home_to_selling.execute()
	assert roles(WORKSPACE) == ["System Manager", "Sales User"]
	assert_the_apps_part_is_on_top_once(SELLING)


def test_the_install_leaves_the_item_list_of_frappe_15_alone():
	frappe.db.delete("Property Setter", {"module": MODULE, "doc_type": "Item"})
	install.apply_settings()
	assert bool(ours("Item", "width")) == (int(frappe.__version__.split(".")[0]) >= 16)


def test_the_list_settings_are_applied():
	for setting in (*LIST_SETTINGS, *item_list_settings(frappe.__version__)):
		value = frappe.get_meta(setting.doctype).get_field(setting.fieldname).get(setting.property)
		assert str(value) == setting.value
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
	install.apply_settings(
		wanted([*frappe.get_installed_apps(), "ua_documents"], enabled, frappe.__version__)
	)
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


def test_the_patch_brings_an_earlier_site_to_the_frappe_16_desk():
	# A site installed before: no width of the item name column, and every block of the app on Home.
	frappe.db.delete("Property Setter", {"module": MODULE, "doc_type": "Item"})
	home = PARTS[1]
	stock = json.loads(shipped(home)["content"])
	earlier = json.dumps(list(home.blocks) + stock)
	frappe.db.set_value("Workspace", home.workspace, "content", earlier, update_modified=False)
	before = frappe.db.get_value("Workspace", home.workspace, "modified")
	fit_frappe_16_desk.execute()
	fit_frappe_16_desk.execute()  # idempotent
	drop_home_repeats.execute()  # the next patch of such a site
	# only from Frappe 16 on: the Report View of Frappe 15 reads the width, so Frappe 15 gets none
	assert [s.fieldname for s in item_list_settings(frappe.__version__)] == frappe.get_all(
		"Property Setter", filters={"module": MODULE, "doc_type": "Item"}, pluck="field_name"
	)
	assert bool(ours("Item", "width")) == (int(frappe.__version__.split(".")[0]) >= 16)
	assert_the_apps_part_is_on_top_once(home)
	assert_stock_intact(home)
	assert frappe.db.get_value("Workspace", home.workspace, "modified") == before


def test_the_patch_keeps_the_width_the_site_set_itself():
	frappe.db.delete("Property Setter", {"module": MODULE, "doc_type": "Item"})
	frappe.make_property_setter(
		{"doctype": "Item", "fieldname": "item_name", "property": "width", "value": "120"},
		is_system_generated=False,
	)
	fit_frappe_16_desk.execute()
	assert not ours("Item", "width")
	frappe.clear_cache(doctype="Item")
	assert frappe.get_meta("Item").get_field("item_name").width == "120"


def default_app():
	return frappe.db.get_single_value("System Settings", "default_app") or None


def test_erpnext_is_the_app_that_opens_after_the_login_from_frappe_16_on():
	# set on install; only from Frappe 16 on: a site on Frappe 15 opens what it opened before
	on_16 = int(frappe.__version__.split(".")[0]) >= 16
	assert default_app() == ("erpnext" if on_16 else None)
	frappe.db.set_single_value("System Settings", "default_app", "")
	open_home_after_login.execute()
	open_home_after_login.execute()  # idempotent
	assert default_app() == ("erpnext" if on_16 else None)
	if on_16:
		from frappe.apps import get_default_path

		frappe.clear_cache()
		frappe.local.system_settings = None  # the copy this process read before the change
		assert get_default_path() == "/desk/home"  # the Home page of ERPNext


def test_the_default_app_the_site_chose_stays_and_a_migrate_does_not_bring_ours_back():
	frappe.db.set_single_value("System Settings", "default_app", "frappe")
	open_home_after_login.execute()
	assert default_app() == "frappe"
	frappe.db.set_single_value("System Settings", "default_app", "")
	install.after_migrate()
	assert default_app() is None
