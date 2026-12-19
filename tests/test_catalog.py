from datetime import date
from pathlib import Path

from sales_desk import catalog, hooks
from sales_desk.catalog import ENOUGH, LOW, NONE, Stock

TODAY = date(2026, 12, 19)


def test_paging_stays_within_bounds():
	assert catalog.page(None, None) == (0, catalog.PAGE_LENGTH)
	assert catalog.page("-5", "0") == (0, 1)
	assert catalog.page(40, 10_000) == (40, catalog.MAX_PAGE_LENGTH)


def test_stock_is_summed_over_warehouses_and_free_is_never_negative():
	bins = [
		{"item_code": "A", "actual_qty": 5, "reserved_qty": 2},
		{"item_code": "A", "actual_qty": 3, "reserved_qty": None},
		{"item_code": "B", "actual_qty": 1, "reserved_qty": 4},
	]
	assert catalog.stock_by_item(bins) == {"A": Stock(8, 2, 6), "B": Stock(1, 4, 0)}


def test_the_stock_state():
	assert catalog.stock_state(Stock(0, 0, 0)) == NONE
	assert catalog.stock_state(Stock(-2, 0, 0)) == NONE
	assert catalog.stock_state(Stock(3, 3, 0)) == LOW  # all of it is reserved
	assert catalog.stock_state(Stock(5, 0, 5), safety_stock=5) == LOW
	assert catalog.stock_state(Stock(6, 0, 6), safety_stock=5) == ENOUGH
	assert catalog.stock_state(Stock(1, 0, 1), safety_stock=None) == ENOUGH


def price(rate, uom="", valid_from=None, valid_upto=None):
	return {"price_list_rate": rate, "uom": uom, "valid_from": valid_from, "valid_upto": valid_upto}


def test_the_price_of_the_stock_unit_valid_today_wins():
	prices = [
		price(1, uom="Box"),
		price(2),
		price(3, uom="Nos"),
		price(4, uom="Nos", valid_from=date(2027, 1, 1)),
		price(5, uom="Nos", valid_upto=date(2026, 12, 1)),
	]
	assert catalog.best_price(prices, "Nos", TODAY)["price_list_rate"] == 3
	assert catalog.best_price(prices[:2], "Nos", TODAY)["price_list_rate"] == 2
	assert catalog.best_price(prices[:1], "Nos", TODAY) is None


def test_the_latest_valid_price_wins():
	prices = [price(1, valid_from=date(2026, 1, 1)), price(2, valid_from=date(2026, 6, 1)), price(3)]
	assert catalog.best_price(prices, "Nos", TODAY)["price_list_rate"] == 2


def item(code, is_stock_item=1, safety_stock=0):
	return {
		"item_code": code,
		"item_name": f"Name {code}",
		"stock_uom": "Nos",
		"is_stock_item": is_stock_item,
		"safety_stock": safety_stock,
	}


def test_rows_keep_the_item_order_and_carry_price_and_stock():
	items = [item("B"), item("A"), item("S", is_stock_item=0)]
	bins = [{"item_code": "A", "actual_qty": 4, "reserved_qty": 1}]
	prices = [dict(price(10), item_code="A", currency="UAH"), dict(price(7), item_code="S", currency="UAH")]
	b, a, s = catalog.rows(items, bins, prices, TODAY)
	assert [b["item_code"], a["item_code"], s["item_code"]] == ["B", "A", "S"]
	assert (a["price"], a["currency"], a["total"], a["reserved"], a["free"], a["state"]) == (
		10,
		"UAH",
		4,
		1,
		3,
		ENOUGH,
	)
	assert (b["price"], b["total"], b["state"]) == (None, 0, NONE)
	assert s["price"] == 7 and not s["is_stock_item"] and "state" not in s


def test_the_dialog_is_on_the_four_sales_documents():
	assert hooks.doctype_js == {
		doctype: "public/js/catalog.js"
		for doctype in ("Quotation", "Sales Order", "Delivery Note", "Sales Invoice")
	}
	assert (Path(hooks.__file__).parent / "public" / "js" / "catalog.js").is_file()


def test_every_text_of_the_dialog_has_a_ukrainian_translation():
	import csv
	import re

	app = Path(hooks.__file__).parent
	texts = set(
		re.findall(r'__\("([^"]+)"', (app / "public" / "js" / "catalog.js").read_text(encoding="utf-8"))
	)
	translated = {row[0] for row in csv.reader((app / "translations" / "uk.csv").open(encoding="utf-8"))}
	stock = {"Search", "Warehouse", "Price List", "Qty", "More"}  # translated by Frappe and ERPNext
	assert texts - stock <= translated, texts - stock - translated
