"""The catalog dialog's rules as plain data and functions (no Frappe import), so that unit tests can check them.

`sales_desk.api.get_catalog_items` reads the records with the user's permissions and hands them here: the stock rows
(`Bin`) are summed per item, each item gets a stock state and the price of the chosen price list.
"""

from collections import namedtuple
from datetime import date

PAGE_LENGTH = 20
MAX_PAGE_LENGTH = 100

# The stock state shown on each row: no stock at all, free stock at or below the item's safety stock, or enough.
NONE, LOW, ENOUGH = "none", "low", "enough"

Stock = namedtuple("Stock", "total reserved free")


def page(start, page_length):
	"""The paging the caller asked for, kept within safe bounds."""
	start = max(int(start or 0), 0)
	page_length = min(max(int(page_length or PAGE_LENGTH), 1), MAX_PAGE_LENGTH)
	return start, page_length


def stock_by_item(bins):
	"""Sum the `Bin` rows (`item_code`, `actual_qty`, `reserved_qty`) per item over the warehouses read."""
	totals = {}
	for row in bins:
		total, reserved = totals.get(row["item_code"], (0.0, 0.0))
		totals[row["item_code"]] = (total + (row["actual_qty"] or 0), reserved + (row["reserved_qty"] or 0))
	return {
		code: Stock(total, reserved, max(total - reserved, 0.0)) for code, (total, reserved) in totals.items()
	}


def stock_state(stock, safety_stock=0):
	if stock.total <= 0:
		return NONE
	if stock.free <= max(safety_stock or 0, 0):
		return LOW
	return ENOUGH


def best_price(prices, uom, today):
	"""The price for `uom` (the unit the document row gets), as the stock price lookup picks it: valid today, for this
	unit or for no unit, the newest `valid_from` first, then the one for this unit. `prices` are `Item Price` rows of
	one item and one price list without a customer, supplier or batch."""
	valid = [
		p
		for p in prices
		if (p.get("uom") or "") in ("", uom)
		and (not p.get("valid_from") or p["valid_from"] <= today)
		and (not p.get("valid_upto") or p["valid_upto"] >= today)
	]
	if not valid:
		return None
	return max(valid, key=lambda p: (p.get("valid_from") or date.min, (p.get("uom") or "") == uom))


def rows(items, bins, prices, today):
	"""One row per item, in the order of `items`: the price (or None) looked up for the unit the document row gets (the
	sales unit, else the stock unit) with the unit it is for and, for a stock item, its stock in the stock unit and
	its state."""
	stock = stock_by_item(bins)
	prices_by_item = {}
	for price in prices:
		prices_by_item.setdefault(price["item_code"], []).append(price)

	result = []
	for item in items:
		uom = item.get("sales_uom") or item["stock_uom"]
		price = best_price(prices_by_item.get(item["item_code"], []), uom, today)
		row = {
			"item_code": item["item_code"],
			"item_name": item["item_name"],
			"stock_uom": item["stock_uom"],
			"price": price["price_list_rate"] if price else None,
			# A price without a unit is per stock unit (the document converts it to the row's unit).
			"price_uom": (price.get("uom") or item["stock_uom"]) if price else None,
			"currency": price["currency"] if price else None,
			"is_stock_item": bool(item["is_stock_item"]),
		}
		if row["is_stock_item"]:
			item_stock = stock.get(item["item_code"], Stock(0.0, 0.0, 0.0))
			row.update(item_stock._asdict(), state=stock_state(item_stock, item.get("safety_stock")))
		result.append(row)
	return result
