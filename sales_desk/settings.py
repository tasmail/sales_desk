"""The standard settings the app applies, as plain data (no Frappe import), so that unit tests can check the rules.

Each setting is a Property Setter, the record Customize Form writes. It is applied only where the site has no Property
Setter of its own for the same doctype, field and property, so a site owner's choice is never overwritten; the site
owner changes or resets it in Customize Form.
"""

from typing import NamedTuple

MODULE = "Sales Desk"

# The Ukrainian print formats of the `ua_documents` app, made the default of their documents.
PRINT_FORMAT_APP = "ua_documents"
PRINT_FORMATS = {
	"Sales Invoice": "UA Payment Invoice",
	"Sales Order": "UA Payment Invoice for Order",
	"Delivery Note": "UA Vydatkova Nakladna Delivery Note",
}


class Setting(NamedTuple):
	doctype: str
	fieldname: str | None  # None: a property of the doctype itself
	property: str
	value: str
	property_type: str


# The sales lists add the filters the standard lacks: the status and delivery date of an order, the date of a delivery
# note, the date and due date of an invoice. The customer, `delivery_status` and `billing_status` of an order and the
# status of a delivery note or an invoice are standard filters already. A patch applies them once on sites installed
# before them.
SALES_LIST_SETTINGS = (
	Setting("Sales Order", "status", "in_standard_filter", "1", "Check"),
	Setting("Sales Order", "delivery_date", "in_standard_filter", "1", "Check"),
	Setting("Delivery Note", "posting_date", "in_standard_filter", "1", "Check"),
	Setting("Sales Invoice", "posting_date", "in_standard_filter", "1", "Check"),
	Setting("Sales Invoice", "due_date", "in_standard_filter", "1", "Check"),
)

# Frappe 16 gives every column of a list the same width, which cuts the name of an item short. The width of the name
# column is a property of its field; no column is hidden (the list scrolls sideways), and Frappe 15 does not read it.
ITEM_LIST_SETTINGS = (Setting("Item", "item_name", "width", "240", "Data"),)

# The Payment Entry list shows the accounts the money moves between and filters by the cheque or reference number.
LIST_SETTINGS = (
	Setting("Payment Entry", "paid_from", "in_list_view", "1", "Check"),
	Setting("Payment Entry", "paid_to", "in_list_view", "1", "Check"),
	Setting("Payment Entry", "reference_no", "in_standard_filter", "1", "Check"),
	*SALES_LIST_SETTINGS,
	*ITEM_LIST_SETTINGS,
)


def wanted(installed_apps, enabled_print_formats):
	"""The settings this site should get: the list settings, and a default print format only with its app installed and
	the format present and enabled."""
	settings = list(LIST_SETTINGS)
	if PRINT_FORMAT_APP in installed_apps:
		settings += [
			Setting(doctype, None, "default_print_format", name, "Data")
			for doctype, name in PRINT_FORMATS.items()
			if name in enabled_print_formats
		]
	return settings


def missing(settings, taken):
	"""The settings whose (doctype, field, property) the site has not set yet; `taken` holds those it has."""
	return [s for s in settings if (s.doctype, s.fieldname or None, s.property) not in taken]
