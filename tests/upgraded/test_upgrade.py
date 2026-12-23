"""Run after `bench migrate` on a site that had the previous version of the app (its own "Sales Desk" pages), and
again after a second migrate: one sales page, the stock one, with the app's part once and nothing stock lost, and the
stock record's `modified` untouched, so a newer workspace that ERPNext ships is still synced."""

import frappe

from sales_desk.patches.move_home_to_selling import OLD_CARD, OLD_PAGES
from sales_desk.selling import WORKSPACE
from tests.integration.test_install import assert_the_apps_part_is_on_top_once
from tests.stock_selling import assert_stock_intact, shipped


def test_the_old_pages_are_gone_and_the_stock_page_has_the_apps_part_once():
	for name in OLD_PAGES:
		assert not frappe.db.exists("Workspace", name), name
	assert not frappe.db.exists("Number Card", OLD_CARD)
	assert not frappe.get_doc("Workspace", WORKSPACE).roles
	assert_the_apps_part_is_on_top_once()


def test_nothing_of_the_stock_workspace_is_lost_and_it_is_not_marked_modified():
	assert_stock_intact()
	stock = frappe.utils.get_datetime(shipped()["modified"])
	assert frappe.db.get_value("Workspace", WORKSPACE, "modified") == stock
