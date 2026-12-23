// Copyright (c) 2026 Andrii Tkachenko. License: AGPL-3.0-or-later.
// The payment of a submitted Sales Order, shared by the order summary of its form and by its list. The rule at the top
// needs no Frappe and is tested with node.

(() => {
	const amount = (value) => Math.round((Number(value) || 0) * 1e6) / 1e6;

	// The payment of a submitted Sales Order from its advance and its submitted invoices (`is_return` marks a credit
	// note). "paid" when the advance covers the total or the order is fully billed and nothing is outstanding on its
	// invoices, and the order has no return; "partly" when something is paid; else "unpaid". An overpaid invoice counts
	// as nothing outstanding. null when an amount is in another currency than the order (the advance and the
	// outstanding amounts are in the party account currency), so no state is shown rather than a wrong one.
	function payment_state(order, invoices) {
		const currency = order.party_account_currency || order.currency;
		if (
			currency !== order.currency ||
			invoices.some((inv) => (inv.party_account_currency || inv.currency) !== currency || inv.currency !== currency)
		) {
			return null;
		}
		const sales = invoices.filter((inv) => !inv.is_return);
		const has_returns = sales.length !== invoices.length;
		const total = amount(order.rounded_total || order.grand_total);
		const advance = amount(order.advance_paid);
		const outstanding = amount(
			sales.reduce((sum, inv) => sum + Math.max(amount(inv.outstanding_amount), 0), 0)
		);
		const paid_on_invoices = sales.some(
			(inv) => amount(inv.outstanding_amount) < amount(inv.rounded_total || inv.grand_total)
		);
		let state = "unpaid";
		if (
			!has_returns &&
			(total <= 0 ||
				advance >= total ||
				(Number(order.per_billed) >= 100 && sales.length && outstanding <= 0))
		) {
			state = "paid";
		} else if (advance > 0 || paid_on_invoices) {
			state = "partly";
		}
		return { state, total, advance, outstanding, invoiced: sales.length > 0 };
	}

	if (typeof frappe === "undefined") {
		module.exports = { payment_state };
		return;
	}

	frappe.provide("sales_desk");
	sales_desk.payment_state = payment_state;

	const STATES = {
		paid: { label: __("Fully paid"), color: "green" },
		partly: { label: __("Partly paid"), color: "orange" },
		unpaid: { label: __("Not paid yet"), color: "red" },
	};
	// The markup of the standard status pill of a list, which shortens its text with an ellipsis where it has no room.
	sales_desk.payment_pill = (state) => {
		const { label, color } = STATES[state];
		return `<span class="indicator-pill ${color} sd-payment ellipsis" title="${label}"><span class="ellipsis">${label}</span></span>`;
	};

	// The submitted invoices of each order, every invoice once per order (the filter on the item table repeats an
	// invoice for each of its rows). null without the right to read invoices: the payment cannot be judged then. Sent
	// as POST: the names of a long list would not fit in the address of a GET request.
	sales_desk.order_invoices = (orders) => {
		if (!orders.length || !frappe.model.can_read("Sales Invoice")) return Promise.resolve(null);
		return frappe
			.call({
				method: "frappe.desk.reportview.get_list",
				type: "POST",
				args: {
					doctype: "Sales Invoice",
					filters: [
						["Sales Invoice Item", "sales_order", "in", orders],
						["docstatus", "=", 1],
					],
					fields: [
						"name",
						"is_return",
						"currency",
						"party_account_currency",
						"grand_total",
						"rounded_total",
						"outstanding_amount",
						"`tabSales Invoice Item`.`sales_order` as sales_order",
					],
					limit: 0,
				},
			})
			.then((r) => {
				const by_order = Object.fromEntries(orders.map((name) => [name, {}]));
				for (const row of r.message || []) by_order[row.sales_order][row.name] = row;
				return Object.fromEntries(orders.map((name) => [name, Object.values(by_order[name])]));
			});
	};
})();
