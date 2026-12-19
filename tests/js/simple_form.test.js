// The rules of the simplified form and the order card, without Frappe: `node --test tests/js`.
const test = require("node:test");
const assert = require("node:assert/strict");
const { hidden_sections, payment_state } = require("../../sales_desk/public/js/simple_form.js");

const KEY = ["customer", "items", "grand_total"];
const section = (...fields) => ({ fields });

test("a section is shown only with a key field", () => {
	const sections = [
		section({ fieldname: "customer" }, { fieldname: "po_no" }),
		section({ fieldname: "tc_name" }, { fieldname: "terms" }),
		section({ fieldname: "items", reqd: 1 }),
		section(),
	];
	const doc = { docstatus: 0, items: [{ item_code: "A" }] };
	assert.deepEqual(hidden_sections(sections, KEY, doc), [false, true, false, true]);
});

test("a draft keeps a section with an empty mandatory field", () => {
	const sections = [section({ fieldname: "debit_to", reqd: 1 }), section({ fieldname: "payments", reqd: 1 })];
	assert.deepEqual(hidden_sections(sections, KEY, { docstatus: 0, payments: [] }), [false, false]);
	assert.deepEqual(hidden_sections(sections, KEY, { docstatus: 0, debit_to: "Debtors", payments: [{}] }), [
		true,
		true,
	]);
	// A submitted document cannot be edited: nothing is kept for its mandatory fields.
	assert.deepEqual(hidden_sections(sections, KEY, { docstatus: 1 }), [true, true]);
});

test("payment state of an order", () => {
	const order = { grand_total: 100, rounded_total: 100, advance_paid: 0, per_billed: 0 };
	assert.equal(payment_state(order, []).state, "unpaid");
	assert.equal(payment_state({ ...order, advance_paid: 30 }, []).state, "partly");
	assert.equal(payment_state({ ...order, advance_paid: 100 }, []).state, "paid");
	assert.equal(payment_state({ ...order, rounded_total: 0, grand_total: 0 }, []).state, "paid");

	const unpaid_invoice = { grand_total: 100, rounded_total: 100, outstanding_amount: 100 };
	assert.equal(payment_state({ ...order, per_billed: 100 }, [unpaid_invoice]).state, "unpaid");
	const half = { ...unpaid_invoice, outstanding_amount: 50 };
	assert.equal(payment_state({ ...order, per_billed: 100 }, [half]).state, "partly");
	const paid = { ...unpaid_invoice, outstanding_amount: 0 };
	assert.equal(payment_state({ ...order, per_billed: 100 }, [paid]).state, "paid");
	// Billed in part: the invoice is paid, the rest of the order is not.
	assert.equal(payment_state({ ...order, per_billed: 40 }, [{ ...paid, grand_total: 40, rounded_total: 40 }]).state, "partly");
});

test("the amounts of the card", () => {
	const order = { grand_total: 100.4, rounded_total: 100, advance_paid: 20, per_billed: 100 };
	const invoices = [
		{ grand_total: 0.1, rounded_total: 0, outstanding_amount: 0.1 },
		{ grand_total: 0.2, rounded_total: 0, outstanding_amount: 0.2 },
	];
	assert.deepEqual(payment_state(order, invoices), { state: "partly", total: 100, advance: 20, outstanding: 0.3 });
});
