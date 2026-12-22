app_name = "sales_desk"
app_title = "Sales Desk"
app_publisher = "Andrii Tkachenko"
app_description = (
	"Sales Desk: a simpler way to work with quotations, orders, delivery notes and invoices in ERPNext"
)
app_email = "foss@foss.ua"
app_license = "AGPL-3.0-or-later"

required_apps = ["erpnext"]

# Once, on install: the stock Selling workspace is hidden from users without the System Manager role (shown again on
# uninstall), and the standard list and print settings are applied where the site has none of its own.
after_install = "sales_desk.setup.install.after_install"
before_uninstall = "sales_desk.setup.install.before_uninstall"

# The catalog dialog (a "Catalog" button on the item table) and the simplified form with the summary card of a
# submitted Sales Order, on the four sales documents.
doctype_js = {
	doctype: ["public/js/payment_state.js", "public/js/catalog.js", "public/js/simple_form.js"]
	for doctype in ("Quotation", "Sales Order", "Delivery Note", "Sales Invoice")
}

# The payment of each submitted order next to its standard status in the Sales Order list.
doctype_list_js = {"Sales Order": ["public/js/payment_state.js", "public/js/sales_order_list.js"]}

# The key fields of the simplified form reach the browser with the session.
boot_session = "sales_desk.simple_form.boot_session"
