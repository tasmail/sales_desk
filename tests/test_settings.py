from sales_desk.settings import (
	ITEM_LIST_SETTINGS,
	LIST_SETTINGS,
	PRINT_FORMATS,
	Setting,
	default_app,
	item_list_settings,
	missing,
	wanted,
)

FORMATS = set(PRINT_FORMATS.values())
V15, V16 = "15.130.1", "16.68.0"


def test_without_the_print_format_app_only_the_list_settings():
	assert wanted(["frappe", "erpnext"], FORMATS, V15) == list(LIST_SETTINGS)


def test_with_the_print_format_app_one_default_per_document():
	defaults = [
		s for s in wanted(["frappe", "erpnext", "ua_documents"], FORMATS, V15) if s not in LIST_SETTINGS
	]
	assert defaults == [
		Setting("Sales Invoice", None, "default_print_format", "UA Payment Invoice", "Data"),
		Setting("Sales Order", None, "default_print_format", "UA Payment Invoice for Order", "Data"),
		Setting("Delivery Note", None, "default_print_format", "UA Vydatkova Nakladna Delivery Note", "Data"),
	]


def test_a_missing_or_disabled_format_is_not_made_the_default():
	settings = wanted(["ua_documents"], {"UA Payment Invoice"}, V15)
	assert [s.doctype for s in settings if s.property == "default_print_format"] == ["Sales Invoice"]


def test_a_setting_the_site_already_has_is_left_alone():
	settings = wanted(["ua_documents"], FORMATS, V15)
	taken = {("Payment Entry", "paid_to", "in_list_view"), ("Sales Order", None, "default_print_format")}
	left = missing(settings, taken)
	assert len(left) == len(settings) - 2
	assert all((s.doctype, s.fieldname, s.property) not in taken for s in left)


def test_the_payment_entry_list_shows_the_accounts_and_filters_by_reference():
	assert {(s.fieldname, s.property) for s in LIST_SETTINGS if s.doctype == "Payment Entry"} == {
		("paid_from", "in_list_view"),
		("paid_to", "in_list_view"),
		("reference_no", "in_standard_filter"),
	}


def test_the_item_list_gets_a_wider_name_column_from_frappe_16_on_and_hides_none():
	assert ITEM_LIST_SETTINGS == (Setting("Item", "item_name", "width", "240", "Data"),)
	assert item_list_settings(V16) == item_list_settings("17.0.0-dev") == ITEM_LIST_SETTINGS
	assert wanted(["frappe", "erpnext"], FORMATS, V16) == [*LIST_SETTINGS, *ITEM_LIST_SETTINGS]


def test_a_site_on_frappe_15_gets_no_item_list_setting():
	# The Report View of Frappe 15 reads the width of a field: nothing of Frappe 15 may change.
	assert item_list_settings(V15) == ()
	assert not [s for s in wanted(["frappe", "erpnext"], FORMATS, V15) if s.doctype == "Item"]
	assert not [s for s in LIST_SETTINGS if s.doctype == "Item"]


def test_the_sales_lists_filter_by_status_and_dates():
	assert {(s.doctype, s.fieldname) for s in LIST_SETTINGS if s.property == "in_standard_filter"} == {
		("Payment Entry", "reference_no"),
		("Sales Order", "status"),
		("Sales Order", "delivery_date"),
		("Delivery Note", "posting_date"),
		("Sales Invoice", "posting_date"),
		("Sales Invoice", "due_date"),
	}


def test_erpnext_opens_after_the_login_on_frappe_16_where_the_site_chose_no_app():
	assert default_app(V16, None) == default_app(V16, "") == default_app("17.0.0-dev", None) == "erpnext"
	assert default_app(V16, "hrms") is None  # the choice of the site stays


def test_a_site_on_frappe_15_keeps_what_opens_after_the_login():
	assert default_app(V15, None) is None
