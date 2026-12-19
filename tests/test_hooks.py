import csv
from pathlib import Path

from sales_desk import hooks


def test_the_app_needs_erpnext_and_is_agpl():
	assert hooks.required_apps == ["erpnext"]
	assert hooks.app_license == "AGPL-3.0-or-later"
	assert hooks.app_publisher == "Andrii Tkachenko"


def test_the_settings_are_applied_on_install_only():
	# A migrate must not undo a site owner's "Reset to Defaults" or role change.
	assert hooks.after_install == "sales_desk.setup.install.after_install"
	assert hooks.before_uninstall == "sales_desk.setup.install.before_uninstall"
	assert not hasattr(hooks, "after_migrate")


def test_the_translations_have_two_columns():
	path = Path(hooks.__file__).parent / "translations" / "uk.csv"
	rows = list(csv.reader(path.open(encoding="utf-8")))
	assert rows and all(len(row) == 2 and row[0] and row[1] for row in rows)
