// The invoice query of the order list and the order summary, with a stand-in for Frappe: `node --test tests/js`.
const test = require("node:test");
const assert = require("node:assert/strict");

const calls = [];
let can_read = true;
globalThis.__ = (text) => text;
globalThis.frappe = {
	provide: (name) => (globalThis[name] = globalThis[name] || {}),
	model: { can_read: () => can_read },
	call: (options) => {
		calls.push(options);
		return Promise.resolve({
			message: [
				{ name: "INV-1", sales_order: "SO-1" },
				{ name: "INV-1", sales_order: "SO-1" }, // one row per item of the invoice
				{ name: "INV-1", sales_order: "SO-2" },
			],
		});
	},
};
require("../../sales_desk/public/js/payment_state.js");

test("the names go in the body of a POST and every invoice is counted once per order", async () => {
	const orders = Array.from({ length: 500 }, (_, i) => `SO-${i + 1}`);
	const invoices = await sales_desk.order_invoices(orders);
	assert.equal(calls.length, 1);
	assert.equal(calls[0].type, "POST");
	assert.deepEqual(calls[0].args.filters[0], ["Sales Invoice Item", "sales_order", "in", orders]);
	assert.deepEqual(
		invoices["SO-1"].map((inv) => inv.name),
		["INV-1"]
	);
	assert.deepEqual(
		invoices["SO-2"].map((inv) => inv.name),
		["INV-1"]
	);
	assert.deepEqual(invoices["SO-3"], []);
});

test("no query without orders or without the right to read invoices", async () => {
	calls.length = 0;
	assert.equal(await sales_desk.order_invoices([]), null);
	can_read = false;
	assert.equal(await sales_desk.order_invoices(["SO-1"]), null);
	assert.equal(calls.length, 0);
});

test("the payment pill has the markup of a list status pill, so a narrow place shortens it", () => {
	assert.equal(
		sales_desk.payment_pill("partly"),
		'<span class="indicator-pill orange sd-payment ellipsis" title="Partly paid">' +
			'<span class="ellipsis">Partly paid</span></span>'
	);
});
