"""The compact workspace file: groups, links and layout agree, and it links only to stock ERPNext."""

import json
from pathlib import Path

import sales_desk

PATH = Path(sales_desk.__file__).parent / "sales_desk" / "workspace" / "sales_desk" / "sales_desk.json"
WORKSPACE = json.loads(PATH.read_text(encoding="utf-8"))


def groups():
	result, current = {}, None
	for link in WORKSPACE["links"]:
		if link["type"] == "Card Break":
			current = result.setdefault(link["label"], [])
		else:
			current.append((link["link_to"], link["link_type"]))
	return result


def test_the_workspace_is_public_ours_and_not_the_stock_one():
	assert WORKSPACE["name"] == WORKSPACE["label"] == WORKSPACE["title"] == "Sales Desk"
	assert WORKSPACE["module"] == "Sales Desk" and WORKSPACE["public"] == 1 and WORKSPACE["roles"] == []
	assert WORKSPACE["sequence_id"] < 6  # just above the stock Selling workspace


def test_the_groups_and_their_links():
	assert groups() == {
		"Documents": [
			("Customer", "DocType"),
			("Quotation", "DocType"),
			("Sales Order", "DocType"),
			("Delivery Note", "DocType"),
			("Sales Invoice", "DocType"),
		],
		"Goods": [("Item", "DocType"), ("Price List", "DocType"), ("Pricing Rule", "DocType")],
		"Reports": [
			("Sales Analytics", "Report"),
			("Sales Register", "Report"),
			("Accounts Receivable", "Report"),
			("Accounts Receivable Summary", "Report"),
			("Gross Profit", "Report"),
		],
		"Settings": [
			("Customer Group", "DocType"),
			("Territory", "DocType"),
			("Sales Person", "DocType"),
			("Selling Settings", "DocType"),
		],
	}


def test_every_group_is_laid_out_once_and_counts_its_links():
	cards = [block["data"]["card_name"] for block in json.loads(WORKSPACE["content"])]
	assert cards == list(groups())
	for link in WORKSPACE["links"]:
		if link["type"] == "Card Break":
			assert link["link_count"] == len(groups()[link["label"]])
		else:
			assert link["is_query_report"] == (link["link_type"] == "Report")
