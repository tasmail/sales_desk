import frappe
import pytest

from sales_desk.api import set_full_form
from sales_desk.simple_form import FULL_FORM_KEY, KEY_FIELDS


def test_every_key_field_is_a_visible_field_of_its_document():
	# Guards against a renamed or removed field in an ERPNext update: the section would silently disappear.
	for doctype, fields in KEY_FIELDS.items():
		meta = frappe.get_meta(doctype)
		for fieldname in fields:
			field = meta.get_field(fieldname)
			assert field and not field.hidden, (doctype, fieldname)


def test_the_session_carries_the_key_fields():
	assert "sales_desk.simple_form.boot_session" in frappe.get_hooks("boot_session")
	bootinfo = frappe._dict()
	for method in frappe.get_hooks("boot_session"):
		frappe.get_attr(method)(bootinfo)
	assert bootinfo.sales_desk["key_fields"] == KEY_FIELDS


@pytest.fixture
def sales_user():
	email = "sd-simple-form@example.com"
	if not frappe.db.exists("User", email):
		user = frappe.get_doc(
			{"doctype": "User", "email": email, "first_name": "Simple", "send_welcome_email": 0}
		)
		user.insert(ignore_permissions=True)
		user.add_roles("Sales User")
	frappe.set_user(email)
	return email


def test_the_simplified_view_is_the_default_and_the_choice_is_per_user(sales_user):
	assert not frappe.defaults.get_user_default(FULL_FORM_KEY)
	set_full_form(1)
	assert frappe.defaults.get_user_default(FULL_FORM_KEY) == "1"
	frappe.set_user("Administrator")
	assert not frappe.defaults.get_user_default(FULL_FORM_KEY)
	frappe.set_user(sales_user)
	set_full_form(0)
	assert not frappe.defaults.get_user_default(FULL_FORM_KEY)
	assert not frappe.db.exists("DefaultValue", {"parent": sales_user, "defkey": FULL_FORM_KEY})
