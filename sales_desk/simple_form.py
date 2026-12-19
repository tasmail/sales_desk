"""The simplified form of the four sales documents, as plain data (no Frappe import).

In the simplified view a form shows only the sections that hold one of the key fields below; every other section and
every tab left without a section is hidden in the browser (`public/js/simple_form.js`). A section with a mandatory field
that is still empty stays visible. The view is on for every user who has not chosen the full form; the choice is a user
default under `FULL_FORM_KEY`, set by the "Full form" and "Simplified form" buttons.
"""

FULL_FORM_KEY = "sales_desk_full_form"

# The party, the warehouse of the items, the items, the taxes (with the shipping rule and the delivery fields next to
# it) and the totals; on a POS invoice also its payments.
KEY_FIELDS = {
	"Quotation": ["party_name", "items", "taxes_and_charges", "grand_total"],
	"Sales Order": ["customer", "set_warehouse", "items", "taxes_and_charges", "grand_total"],
	"Delivery Note": ["customer", "set_warehouse", "items", "taxes_and_charges", "grand_total"],
	"Sales Invoice": ["customer", "set_warehouse", "items", "taxes_and_charges", "grand_total", "payments"],
}


def boot_session(bootinfo):
	"""The key fields reach the browser with the session, so the form needs no extra call."""
	bootinfo["sales_desk"] = {"key_fields": KEY_FIELDS, "full_form_key": FULL_FORM_KEY}
