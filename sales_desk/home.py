"""The app's part of the stock "Home" workspace (see `sales_desk.workspace` for how a part is added and removed): the
daily actions, the key figures of the default company, the documents that need attention and sales by month. The stock
blocks of the page stay below it.

Two of the figures are the app's Selling cards under another label; the stock value card and the monthly chart are
ERPNext's own records. The Home of ERPNext 16 shows the stock value card itself, so there the app does not show it a
second time. Each counter is the filter of the list it opens.
"""

from sales_desk.workspace import Part, block, counter, header, shortcut

WORKSPACE = "Home"

DAILY = (
	shortcut("New Order", "Sales Order"),
	shortcut("New Invoice", "Sales Invoice"),
	shortcut("Receive Payment", "Payment Entry"),
	shortcut("Order from Supplier", "Purchase Order"),
)
ATTENTION = (
	counter(
		"Customer invoices",
		"Sales Invoice",
		"Red",
		"{} overdue",
		{"status": ["in", ["Overdue", "Overdue and Discounted"]]},
	),
	counter("Supplier invoices", "Purchase Invoice", "Red", "{} overdue", {"status": "Overdue"}),
	# by status, a filter field of the list: a list opened with `docstatus` 0 showed every invoice
	counter("Draft invoices", "Sales Invoice", "Yellow", "{} not submitted", {"status": "Draft"}),
	counter(
		"Customer orders",
		"Sales Order",
		"Orange",
		"{} to deliver",
		{"status": ["in", ["To Deliver and Bill", "To Deliver"]]},
	),
	counter(
		"Orders to suppliers",
		"Purchase Order",
		"Blue",
		"{} to receive",
		{"status": ["in", ["To Receive and Bill", "To Receive"]]},
	),
	counter("Purchase requests", "Material Request", "Grey", "{} pending", {"status": "Pending"}),
)
SHORTCUTS = DAILY + ATTENTION

NUMBER_CARDS = (
	{"number_card_name": "Sales Desk Sales This Month", "label": "Sales This Month"},
	{"number_card_name": "Sales Desk Received This Month", "label": "Received This Month"},
	{"number_card_name": "Sales Desk Unpaid Amount", "label": "Customers Owe"},
	{"number_card_name": "Sales Desk Purchases This Month", "label": "Purchases This Month"},
	{"number_card_name": "Sales Desk Owed to Suppliers", "label": "Owed to Suppliers"},
	{"number_card_name": "Total Stock Value", "label": "Total Stock Value"},
)
CHARTS = ({"chart_name": "Outgoing Bills (Sales Invoice)", "label": "Sales by Month"},)


def _shortcuts(name, rows, col):
	return (
		block(f"sd-home-{name}-{i}", "shortcut", col, shortcut_name=s["label"]) for i, s in enumerate(rows)
	)


BLOCKS = (
	header("sd-home-head-0", "Daily work"),
	*_shortcuts("new", DAILY, 3),
	*(
		block(f"sd-home-number-{i}", "number_card", 4, number_card_name=c["label"])
		for i, c in enumerate(NUMBER_CARDS)
	),
	header("sd-home-head-1", "Needs attention"),
	*_shortcuts("list", ATTENTION, 4),
	*(block(f"sd-home-chart-{i}", "chart", 12, chart_name=c["label"]) for i, c in enumerate(CHARTS)),
)

PART = Part(WORKSPACE, SHORTCUTS, NUMBER_CARDS, CHARTS, BLOCKS)
