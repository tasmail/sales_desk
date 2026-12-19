app_name = "sales_desk"
app_title = "Sales Desk"
app_publisher = "Andrii Tkachenko"
app_description = (
	"Sales Desk: a simpler way to work with quotations, orders, delivery notes and invoices in ERPNext"
)
app_email = "foss@foss.ua"
app_license = "AGPL-3.0-or-later"

required_apps = ["erpnext"]

# The stock Selling workspace is hidden from users without the System Manager role on install (and shown again on
# uninstall); the standard list and print settings are applied where the site has none of its own.
after_install = "sales_desk.setup.install.after_install"
after_migrate = "sales_desk.setup.install.after_migrate"
before_uninstall = "sales_desk.setup.install.before_uninstall"
