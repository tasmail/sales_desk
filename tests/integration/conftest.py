"""Integration tests on a bench with ERPNext.

Run from a bench: `SD_SITE=test_site SD_SITES_PATH=<bench>/sites python -m pytest tests/integration`. Every test runs as
Administrator and is rolled back; they are meant for a throwaway site.
"""

import os

import frappe
import pytest

SITE = os.environ.get("SD_SITE", "test_site")
SITES_PATH = os.environ.get("SD_SITES_PATH", ".")


@pytest.fixture(scope="session", autouse=True)
def site():
	frappe.init(site=SITE, sites_path=SITES_PATH)
	frappe.connect()
	frappe.set_user("Administrator")
	yield
	frappe.destroy()


@pytest.fixture(autouse=True)
def clean():
	frappe.set_user("Administrator")
	yield
	frappe.set_user("Administrator")
	frappe.db.rollback()
	frappe.clear_cache()
