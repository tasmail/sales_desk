"""The one read method of the catalog dialog. The rules live in `sales_desk.catalog`; this file only reads records."""

import frappe
from frappe.utils import cint, getdate

from sales_desk import catalog


@frappe.whitelist()
def get_catalog_items(
	txt="", item_group=None, warehouse=None, price_list=None, in_stock_only=0, start=0, page_length=None
):
	"""A page of sales items with the price of `price_list` and the stock of `warehouse` (all warehouses when empty).

	Items and stock are read with `frappe.get_list`, so the user's role and user permissions apply (a user limited to
	some warehouses sees the stock of those only)."""
	start, page_length = catalog.page(start, page_length)
	if warehouse:
		frappe.has_permission("Warehouse", "select", doc=warehouse, throw=True)
	if price_list:
		frappe.has_permission("Price List", "select", doc=price_list, throw=True)

	filters = {"disabled": 0, "has_variants": 0, "is_sales_item": 1}
	if item_group:
		filters["item_group"] = ["descendants of (inclusive)", item_group]
	bin_filters = {"warehouse": warehouse} if warehouse else {}
	if cint(in_stock_only):
		in_stock = frappe.get_list(
			"Bin", filters={**bin_filters, "actual_qty": [">", 0]}, pluck="item_code", distinct=True
		)
		filters["name"] = ["in", in_stock or [""]]

	or_filters = None
	if txt:
		or_filters = [["name", "like", f"%{txt}%"], ["item_name", "like", f"%{txt}%"]]
		barcode_item = frappe.db.get_value("Item Barcode", {"barcode": txt}, "parent")
		if barcode_item:
			or_filters.append(["name", "=", barcode_item])

	items = frappe.get_list(
		"Item",
		filters=filters,
		or_filters=or_filters,
		fields=["name as item_code", "item_name", "stock_uom", "image", "is_stock_item", "safety_stock"],
		order_by="item_name asc, name asc",
		limit_start=start,
		limit_page_length=page_length,
	)
	codes = [item.item_code for item in items]
	if not codes:
		return []

	bins = frappe.get_list(
		"Bin",
		filters={**bin_filters, "item_code": ["in", codes]},
		fields=["item_code", "actual_qty", "reserved_qty"],
	)
	prices = []
	if price_list:
		# `Item Price` is readable by the price managers only, while every user who may use a price list gets its rates
		# on the sales documents through the stock price lookup. So, as there, the check is on the price list (above) and
		# on the items (read with the user's permissions); the rows are the list prices without customer or batch.
		prices = frappe.get_all(
			"Item Price",
			filters={
				"price_list": price_list,
				"item_code": ["in", codes],
				"customer": ["is", "not set"],
				"supplier": ["is", "not set"],
				"batch_no": ["is", "not set"],
			},
			fields=["item_code", "uom", "price_list_rate", "currency", "valid_from", "valid_upto"],
		)
	return catalog.rows(items, bins, prices, getdate())
