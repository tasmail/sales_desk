"""Run after `bench migrate` on a site that had the previous version of the app (its own "Sales Desk" pages, or the
Selling part without the Home part, or the earlier Home part), and again after a second migrate: the app's part once on each stock page, no widget twice, the
old pages gone, nothing stock lost, and the stock records' `modified` untouched, so a newer workspace that ERPNext
ships is still synced."""

import json

import frappe
import pytest

from sales_desk.home import PART as HOME
from sales_desk.patches import update_home_part
from sales_desk.patches.move_home_to_selling import OLD_CARD, OLD_PAGES
from sales_desk.selling import PART as SELLING
from sales_desk.setup.install import PARTS
from tests.integration.test_install import assert_the_apps_part_is_on_top_once
from tests.stock_workspace import assert_stock_intact, shipped


def test_the_old_pages_are_gone():
	for name in OLD_PAGES:
		assert not frappe.db.exists("Workspace", name), name
	assert not frappe.db.exists("Number Card", OLD_CARD)
	assert not frappe.get_doc("Workspace", SELLING.workspace).roles


@pytest.mark.parametrize("part", PARTS, ids=lambda part: part.workspace)
def test_each_stock_page_has_the_apps_part_once_loses_nothing_and_is_not_marked_modified(part):
	assert_the_apps_part_is_on_top_once(part)
	assert_stock_intact(part)
	stock = frappe.utils.get_datetime(shipped(part)["modified"])
	assert frappe.db.get_value("Workspace", part.workspace, "modified") == stock


def test_the_home_part_is_the_current_one():
	home = frappe.get_doc("Workspace", HOME.workspace)
	drafts = [row.stats_filter for row in home.shortcuts if row.label == "Draft invoices"]
	assert [json.loads(f) for f in drafts] == [{"status": "Draft"}]
	assert not {s["label"] for s in update_home_part.OLD_SECTIONS} & {row.label for row in home.shortcuts}
	assert update_home_part.OLD_BLOCKS[0]["id"] not in {b.get("id") for b in json.loads(home.content)}


def test_the_item_list_has_the_wider_name_column_from_frappe_16_on():
	frappe.clear_cache(doctype="Item")
	# from Frappe 16 on only: a site on Frappe 15 keeps its Item field as it is
	expected = "240" if int(frappe.__version__.split(".")[0]) >= 16 else None
	assert (frappe.get_meta("Item").get_field("item_name").width or None) == expected


def test_erpnext_opens_after_the_login_from_frappe_16_on():
	# the patch of this change, on a site that had the previous version; a site on Frappe 15 is not changed
	expected = "erpnext" if int(frappe.__version__.split(".")[0]) >= 16 else None
	assert (frappe.db.get_single_value("System Settings", "default_app") or None) == expected


def test_the_home_has_no_stock_block_the_part_replaces_and_keeps_its_widget_rows():
	# ERPNext 15 ships none of these blocks: there the page is as before
	home = frappe.get_doc("Workspace", HOME.workspace)
	replaced = [block for block, _ours in HOME.replaced]
	assert not [b for b in json.loads(home.content) if b in replaced]
	assert not [b for b in json.loads(home.content) if b in [block for block, _col in HOME.resized]]
	stock = shipped(HOME)
	assert [
		row.label for row in home.number_cards if row.label in {r["label"] for r in stock["number_cards"]}
	] == [r["label"] for r in stock["number_cards"]]
