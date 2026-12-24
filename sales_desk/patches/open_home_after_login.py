"""Bring a site installed before it the default app of Frappe 16: ERPNext, whose Home page then opens after the login
instead of the page with the icons of the apps. A site that has chosen a default app keeps it, and a site on Frappe 15
is not changed."""

from sales_desk.setup.install import apply_default_app


def execute():
	apply_default_app()
