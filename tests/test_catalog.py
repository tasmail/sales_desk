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


def test_only_prices_valid_today_for_the_unit_or_no_unit_count():
	prices = [
		price(1, uom="Box"),
		price(2, valid_from=date(2027, 1, 1)),
		price(3, valid_upto=date(2026, 12, 1)),
	]
	assert catalog.best_price(prices, "Nos", TODAY) is None
	assert catalog.best_price([*prices, price(4, valid_upto=TODAY)], "Nos", TODAY)["price_list_rate"] == 4


def test_the_newest_valid_from_wins_before_the_unit():
	prices = [
		price(1, uom="Nos"),
		price(2, valid_from=date(2026, 6, 1)),
		price(3, valid_from=date(2026, 1, 1)),
	]
	assert catalog.best_price(prices, "Nos", TODAY)["price_list_rate"] == 2


def test_with_the_same_valid_from_the_price_for_the_unit_wins():
	prices = [price(1), price(2, uom="Nos"), price(3)]
	assert catalog.best_price(prices, "Nos", TODAY)["price_list_rate"] == 2


def item(code, is_stock_item=1, safety_stock=0, sales_uom=None):
	return {
		"item_code": code,
		"item_name": f"Name {code}",
		"stock_uom": "Nos",
		"sales_uom": sales_uom,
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


def test_the_price_is_looked_up_for_the_sales_unit_and_says_its_unit():
	items = [item("A", sales_uom="Box"), item("B", sales_uom="Box")]
	prices = [
		dict(price(5, uom="Nos"), item_code="A", currency="UAH"),
		dict(price(60, uom="Box"), item_code="A", currency="UAH"),
		dict(price(5), item_code="B", currency="UAH"),
	]
	a, b = catalog.rows(items, [], prices, TODAY)
	assert (a["price"], a["price_uom"]) == (60, "Box")
	assert (b["price"], b["price_uom"]) == (5, "Nos")  # no unit: per stock unit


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
