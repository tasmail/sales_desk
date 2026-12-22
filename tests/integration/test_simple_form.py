import frappe
from frappe.desk import reportview

from sales_desk.patches.remove_full_form_choice import execute
from sales_desk.simple_form import KEY_FIELDS


def test_every_key_field_is_a_visible_field_of_its_document():
	# Guards against a renamed or removed field in an ERPNext update: the section would silently disappear.
	for doctype, fields in KEY_FIELDS.items():
		meta = frappe.get_meta(doctype)
		for fieldname in fields:
			field = meta.get_field(fieldname)
			assert field and not field.hidden, (doctype, fieldname)


def test_a_custom_field_reaches_the_form_marked_as_custom():
	# The simplified view keeps every section with such a field (the delivery block of another app, for example).
	# An HTML field has no column, so no table change outlives the rollback.
	frappe.get_doc(
		{
			"doctype": "Custom Field",
			"dt": "Sales Order",
			"fieldname": "sd_test_block",
			"fieldtype": "HTML",
			"label": "Test block",
			"insert_after": "incoterm",
		}
	).insert()
	frappe.clear_cache(doctype="Sales Order")
	assert frappe.get_meta("Sales Order").get_field("sd_test_block").is_custom_field == 1


def test_the_session_carries_the_key_fields():
	assert "sales_desk.simple_form.boot_session" in frappe.get_hooks("boot_session")
	bootinfo = frappe._dict()
	frappe.get_attr("sales_desk.simple_form.boot_session")(bootinfo)
	assert bootinfo.sales_desk["key_fields"] == KEY_FIELDS


def test_the_patch_removes_the_old_choice_of_the_full_form():
	frappe.defaults.set_user_default("sales_desk_full_form", 1, "Administrator")
	assert frappe.db.exists("DefaultValue", {"defkey": "sales_desk_full_form"})
	execute()
	assert not frappe.db.exists("DefaultValue", {"defkey": "sales_desk_full_form"})


def test_the_invoices_of_the_orders_are_read_with_their_order():
	# The query of `payment_state.js` (`order_invoices`), as the list and the order summary send it.
	frappe.local.form_dict = frappe._dict(
		doctype="Sales Invoice",
		filters=[
			["Sales Invoice Item", "sales_order", "in", ["SO-NONE-1", "SO-NONE-2"]],
			["docstatus", "=", 1],
		],
		fields=[
			"name",
			"is_return",
			"currency",
			"party_account_currency",
			"grand_total",
			"rounded_total",
			"outstanding_amount",
			"`tabSales Invoice Item`.`sales_order` as sales_order",
		],
		limit=0,
	)
	assert reportview.get_list() == []
