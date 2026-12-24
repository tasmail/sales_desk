"""The app's part of the stock "Home" workspace (see `sales_desk.workspace` for how a part is added and removed): the
daily actions, the key figures of the default company, the documents that need attention and sales by month. The stock
blocks of the page stay below it.

Two of the figures are the app's Selling cards under another label; the stock value card and the monthly chart are
ERPNext's own records. The Home of ERPNext 16 shows the stock value card itself, so there the app does not show it a
second time. Each counter is the filter of the list it opens.

The Home of ERPNext 16 also lays out blocks that repeat the app's part, and three cards for the system administrator
(`REPLACED`). They leave the layout of the page; each stays where it belongs: the two create buttons on the Selling
page and in the Invoicing menu, the two order cards on the Selling and Buying pages, the system cards on the Users and
System pages. Every other stock block stays: it shows what the app's part does not. Without those seven the rows of
the page no longer fill (a button and two cards stood stretched beside the charts), so the four buttons left become
two rows of two and the last six of the ten cards left two rows of three (`RESIZED`); the charts stand as a pair.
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

# A stock block of the ERPNext 16 Home, exactly as shipped, and the app's block that shows the same (None: a system card)
REPLACED = (
	(block("fac009a082", "shortcut", 4, shortcut_name="New Sales Invoice"), "sd-home-new-1"),
	(block("4638988c49", "shortcut", 4, shortcut_name="New Payment Entry"), "sd-home-new-2"),
	(block("9a06eaa371", "number_card", 3, number_card_name="Orders to Deliver"), "sd-home-list-3"),
	(block("9e1ca01561", "number_card", 3, number_card_name="Purchases to Receive"), "sd-home-list-4"),
	(block("41747c2d40", "number_card", 4, number_card_name="Users"), None),
	(block("f28c9b0a3b", "number_card", 4, number_card_name="Error Logs"), None),
	(block("efa30716f3", "number_card", 4, number_card_name="Failed Scheduled Jobs"), None),
)

# Stock blocks of the ERPNext 16 Home, exactly as shipped, and the width that fills the rows without `REPLACED`
RESIZED = (
	(block("533dc0542e", "shortcut", 4, shortcut_name="New Purchase Invoice"), 6),
	(block("20557a312b", "shortcut", 4, shortcut_name="New Journal Entry"), 6),
	(block("b9406c4357", "shortcut", 4, shortcut_name="New Customer"), 6),
	(block("fc03efe15d", "shortcut", 4, shortcut_name="New Item"), 6),
	(block("99d7a45382", "number_card", 3, number_card_name="Orders to Bill"), 4),
	(block("2a88d0358a", "number_card", 3, number_card_name="Purchases to Bill"), 4),
	(block("cf2ae48212", "number_card", 3, number_card_name="Active Customers"), 4),
	(block("d3aa04bef5", "number_card", 3, number_card_name="Active Suppliers"), 4),
	(block("a02126731c", "number_card", 3, number_card_name="Total Active Items"), 4),
	(block("ba3943fb2d", "number_card", 3, number_card_name="Total Stock Value"), 4),
)

PART = Part(WORKSPACE, SHORTCUTS, NUMBER_CARDS, CHARTS, BLOCKS, REPLACED, RESIZED)
