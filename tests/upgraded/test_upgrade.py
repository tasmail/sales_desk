"""Run after `bench migrate` on a site that had the previous version of the app (its own "Sales Desk" pages, or the
Selling part without the Home part), and again after a second migrate: the app's part once on each stock page, the
old pages gone, nothing stock lost, and the stock records' `modified` untouched, so a newer workspace that ERPNext
ships is still synced."""

import frappe
import pytest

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
