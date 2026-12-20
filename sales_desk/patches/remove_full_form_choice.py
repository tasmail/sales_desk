"""Delete the users' choice of the full form: the simplified form is on for everyone now."""

import frappe


def execute():
	frappe.db.delete("DefaultValue", {"defkey": "sales_desk_full_form"})
