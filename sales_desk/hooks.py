app_name = "sales_desk"
app_title = "Sales Desk"
app_publisher = "Andrii Tkachenko"
app_description = (
	"Sales Desk: a simpler way to work with quotations, orders, delivery notes and invoices in ERPNext"
)
app_email = "foss@foss.ua"
app_license = "AGPL-3.0-or-later"

required_apps = ["erpnext"]

# On install and after every migrate (an ERPNext upgrade may replace a stock workspace): the app's shortcuts, number
# cards and chart are added on top of the stock Selling and Home workspaces, each when it has none of them; the
# uninstall removes only those. Once, on install: the standard list and print settings are applied where the site has
# none of its own.
after_install = "sales_desk.setup.install.after_install"
after_migrate = "sales_desk.setup.install.after_migrate"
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
