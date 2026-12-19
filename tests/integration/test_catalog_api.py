import frappe
import pytest
from frappe.utils.nestedset import get_root_of

from sales_desk.api import get_catalog_items

PRICES = "SD Catalog Prices"
GROUP = "SD Catalog Group"


def insert(doc):
	return frappe.get_doc(doc).insert(ignore_permissions=True)


def group(name, parent):
	return insert(
		{"doctype": "Item Group", "item_group_name": name, "parent_item_group": parent, "is_group": 1}
	).name


def item(code, item_group, is_stock_item=1, barcode=None):
	insert(
		{
			"doctype": "Item",
			"item_code": code,
			"item_name": code,
			"item_group": item_group,
			"stock_uom": "Nos",
			"is_stock_item": is_stock_item,
			"is_sales_item": 1,
			"barcodes": [{"barcode": barcode}] if barcode else [],
		}
	)


@pytest.fixture
def data():
	"""Two warehouses, a group with a subgroup and items with stock, without stock and without a stock record."""
	company = frappe.get_all("Company", pluck="name", limit=1)[0]
	currency = frappe.get_cached_value("Company", company, "default_currency")
	a, b = (
		insert({"doctype": "Warehouse", "warehouse_name": f"SD Catalog {x}", "company": company}).name
		for x in ("A", "B")
	)
	sub = group("SD Catalog Sub", group(GROUP, get_root_of("Item Group")))
	other = group("SD Catalog Other", get_root_of("Item Group"))
	item("SD Catalog 1", sub)
	item("SD Catalog 2", GROUP, barcode="SDCAT0002")
	item("SD Catalog Service", GROUP, is_stock_item=0)
	item("SD Catalog Other", other)
	insert(
		{"doctype": "Bin", "item_code": "SD Catalog 1", "warehouse": a, "actual_qty": 5, "reserved_qty": 2}
	)
	insert({"doctype": "Bin", "item_code": "SD Catalog 1", "warehouse": b, "actual_qty": 3})
	insert({"doctype": "Bin", "item_code": "SD Catalog Other", "warehouse": b, "actual_qty": 1})
	insert({"doctype": "Price List", "price_list_name": PRICES, "selling": 1, "currency": currency})
	for code, rate in (("SD Catalog 1", 100), ("SD Catalog Service", 50)):
		insert({"doctype": "Item Price", "price_list": PRICES, "item_code": code, "price_list_rate": rate})
	return frappe._dict(a=a, b=b, currency=currency)


def by_code(rows):
	return {row["item_code"]: row for row in rows}


def test_a_group_shows_its_items_and_those_of_its_subgroups_with_price_and_stock(data):
	rows = by_code(get_catalog_items(item_group=GROUP, price_list=PRICES))
	assert set(rows) == {"SD Catalog 1", "SD Catalog 2", "SD Catalog Service"}
	first = rows["SD Catalog 1"]
	assert (first["total"], first["reserved"], first["free"], first["state"]) == (8, 2, 6, "enough")
	assert (first["price"], first["currency"]) == (100, data.currency)
	assert (rows["SD Catalog 2"]["state"], rows["SD Catalog 2"]["price"]) == ("none", None)
	assert rows["SD Catalog Service"]["price"] == 50 and "state" not in rows["SD Catalog Service"]


def test_the_warehouse_filter_shows_the_stock_of_that_warehouse_only(data):
	rows = by_code(get_catalog_items(item_group=GROUP, warehouse=data.b))
	assert (rows["SD Catalog 1"]["total"], rows["SD Catalog 1"]["reserved"]) == (3, 0)
	assert rows["SD Catalog 1"]["price"] is None  # no price list chosen


def test_in_stock_only(data):
	assert [r["item_code"] for r in get_catalog_items(item_group=GROUP, in_stock_only=1)] == ["SD Catalog 1"]
	rows = get_catalog_items(txt="SD Catalog", warehouse=data.a, in_stock_only=1)
	assert [r["item_code"] for r in rows] == ["SD Catalog 1"]


def test_search_by_name_code_and_barcode_and_paging(data):
	assert [r["item_code"] for r in get_catalog_items(txt="Catalog Serv")] == ["SD Catalog Service"]
	assert [r["item_code"] for r in get_catalog_items(txt="SDCAT0002")] == ["SD Catalog 2"]
	page = get_catalog_items(item_group=GROUP, start=1, page_length=1)
	assert [r["item_code"] for r in page] == ["SD Catalog 2"]


def user(email, roles):
	return insert(
		{
			"doctype": "User",
			"email": email,
			"first_name": "SD",
			"send_welcome_email": 0,
			"roles": [{"role": role} for role in roles],
		}
	).name


def test_a_user_without_access_to_items_is_refused(data):
	frappe.set_user(user("sd-catalog-nobody@example.com", []))
	with pytest.raises(frappe.PermissionError):
		get_catalog_items(item_group=GROUP)


def test_a_sales_user_sees_prices_and_only_the_stock_of_permitted_warehouses(data):
	email = user("sd-catalog-sales@example.com", ["Sales User"])
	insert({"doctype": "User Permission", "user": email, "allow": "Warehouse", "for_value": data.a})
	frappe.set_user(email)
	rows = by_code(get_catalog_items(item_group=GROUP, price_list=PRICES))
	assert (rows["SD Catalog 1"]["total"], rows["SD Catalog 1"]["price"]) == (5, 100)
	with pytest.raises(frappe.PermissionError):
		get_catalog_items(item_group=GROUP, warehouse=data.b)
