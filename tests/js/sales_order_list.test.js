// The default column widths of the Sales Order list on Frappe 16: `node --test tests/js`.
const test = require("node:test");
const assert = require("node:assert/strict");
const { WIDTHS, default_widths } = require("../../sales_desk/public/js/sales_order_list.js");

// The columns of the standard list of ERPNext 16: the total and the two percentages come with their own width.
const columns = () => [
	{ type: "Subject", df: { fieldname: "customer_name" } },
	{ type: "Tag", df: { fieldname: "_user_tags", width: null } },
	{ type: "Status" },
	{ type: "Field", df: { fieldname: "delivery_date" } },
	{ type: "Field", df: { fieldname: "grand_total", width: "150px" } },
	{ type: "Field", df: { fieldname: "per_delivered", width: "100px" } },
	{ type: "Field", df: { fieldname: "name" } },
];

test("the customer, the status and the delivery date get a width and no other column does", () => {
	assert.deepEqual(default_widths(columns(), WIDTHS), { customer_name: 380, status_field: 130, delivery_date: 95 });
});

test("the customer, the status, the date and the standard total fit beside the sidebar of a 1280 px screen", () => {
	// 812 px are left for the columns there (measured on Frappe 16.68); the total is 150 px wide, a gap is 15 px
	const shown = [WIDTHS.customer_name, WIDTHS.status_field, WIDTHS.delivery_date, 150];
	assert.ok(shown.reduce((sum, width) => sum + width, 0) + 15 * (shown.length - 1) <= 812);
	assert.ok(Object.values(WIDTHS).every((width) => width >= 50 && width <= 400)); // the limits of Frappe 16
});

test("a width the user or the site set stays", () => {
	const own = columns();
	own[0].df.width = 200;
	own[2].df = { fieldname: "status_field", width: 90 };
	assert.deepEqual(default_widths(own, WIDTHS), { delivery_date: 95 });
});

test("a list with other columns gets nothing", () => {
	assert.deepEqual(default_widths([{ type: "Subject", df: { fieldname: "name" } }, { type: "Status" }], {}), {});
});
