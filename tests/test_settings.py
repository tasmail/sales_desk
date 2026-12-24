from sales_desk.settings import LIST_SETTINGS, PRINT_FORMATS, Setting, missing, wanted

FORMATS = set(PRINT_FORMATS.values())


def test_without_the_print_format_app_only_the_list_settings():
	assert wanted(["frappe", "erpnext"], FORMATS) == list(LIST_SETTINGS)


def test_with_the_print_format_app_one_default_per_document():
	defaults = [s for s in wanted(["frappe", "erpnext", "ua_documents"], FORMATS) if s not in LIST_SETTINGS]
	assert defaults == [
		Setting("Sales Invoice", None, "default_print_format", "UA Payment Invoice", "Data"),
		Setting("Sales Order", None, "default_print_format", "UA Payment Invoice for Order", "Data"),
		Setting("Delivery Note", None, "default_print_format", "UA Vydatkova Nakladna Delivery Note", "Data"),
	]


def test_a_missing_or_disabled_format_is_not_made_the_default():
	settings = wanted(["ua_documents"], {"UA Payment Invoice"})
	assert [s.doctype for s in settings if s.property == "default_print_format"] == ["Sales Invoice"]


def test_a_setting_the_site_already_has_is_left_alone():
	settings = wanted(["ua_documents"], FORMATS)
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


def test_the_item_list_gets_a_wider_name_column_and_hides_none():
	assert [s for s in LIST_SETTINGS if s.doctype == "Item"] == [
		Setting("Item", "item_name", "width", "240", "Data")
	]


def test_the_sales_lists_filter_by_status_and_dates():
	assert {(s.doctype, s.fieldname) for s in LIST_SETTINGS if s.property == "in_standard_filter"} == {
		("Payment Entry", "reference_no"),
		("Sales Order", "status"),
		("Sales Order", "delivery_date"),
		("Delivery Note", "posting_date"),
		("Sales Invoice", "posting_date"),
		("Sales Invoice", "due_date"),
	}
