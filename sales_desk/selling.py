"""The app's part of the stock "Selling" workspace (see `sales_desk.workspace` for how a part is added and removed).

The stock workspace counts the orders to deliver in its "Sales Order" shortcut, so the app has no card for that figure.
"""

from sales_desk.workspace import Part, block, counter, header, shortcut

WORKSPACE = "Selling"

SHORTCUTS = (
	shortcut("New Order", "Sales Order"),
	shortcut("New Invoice", "Sales Invoice"),
	shortcut("New Quotation", "Quotation"),
	shortcut("New Customer", "Customer"),
	counter(
		"Orders",
		"Sales Order",
		"Blue",
		"{} in work",
		{"status": ["in", ["To Deliver and Bill", "To Bill", "To Deliver"]]},
	),
	counter(
		"Invoices", "Sales Invoice", "Orange", "{} unpaid", {"docstatus": 1, "outstanding_amount": [">", 0]}
	),
	counter("Delivery notes", "Delivery Note", "Yellow", "{} drafts", {"docstatus": 0}),
	counter(
		"Quotations",
		"Quotation",
		"Purple",
		"{} open",
		{"status": ["in", ["Open", "Replied", "Partially Ordered"]]},
	),
	counter("Customers", "Customer", "Grey", "{} active", {"disabled": 0}),
	counter("Goods", "Item", "Grey", "{} for sale", {"disabled": 0, "is_sales_item": 1}),
)

# The record name carries the app's prefix.
NUMBER_CARDS = tuple(
	{"number_card_name": "Sales Desk " + label, "label": label}
	for label in ("Sales This Month", "Sales Today", "Unpaid Amount", "Overdue Invoices")
)
CHARTS = ({"chart_name": "Sales Desk Weekly Sales", "label": "Weekly Sales"},)

BLOCKS = (
	header("sd-head-0", "Create"),
	*(block(f"sd-new-{i}", "shortcut", 3, shortcut_name=s["label"]) for i, s in enumerate(SHORTCUTS[:4])),
	*(
		block(f"sd-number-{i}", "number_card", 3, number_card_name=c["label"])
		for i, c in enumerate(NUMBER_CARDS)
	),
	*(block(f"sd-chart-{i}", "chart", 12, chart_name=c["label"]) for i, c in enumerate(CHARTS)),
	header("sd-head-1", "Lists"),
	*(block(f"sd-list-{i}", "shortcut", 4, shortcut_name=s["label"]) for i, s in enumerate(SHORTCUTS[4:])),
)

PART = Part(WORKSPACE, SHORTCUTS, NUMBER_CARDS, CHARTS, BLOCKS)
