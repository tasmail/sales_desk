// Copyright (c) 2026 Andrii Tkachenko. License: AGPL-3.0-or-later.
// The Sales Order list: each submitted order shows its payment, "Fully paid", "Partly paid" or "Not paid yet", by the
// rule of the order summary (`payment_state.js`), at the right end of the customer column. That column is the widest
// one and the only one a phone shows; the standard status (delivery and billing) keeps its own column. The standard
// list settings stay; this only adds to them.

(() => {
	// The pill keeps its full width and the customer name gives way to it with an ellipsis.
	frappe.dom.set_style(
		`.list-subject:has(> .sd-payment) > span:not(.select-like, .sd-payment) {
			flex-shrink: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
		}
		.list-subject > .sd-payment { flex-shrink: 0; margin-left: auto; }`,
		"sales-desk-order-list"
	);

	const settings = (frappe.listview_settings["Sales Order"] = frappe.listview_settings["Sales Order"] || {});
	settings.add_fields = (settings.add_fields || []).concat([
		"currency",
		"party_account_currency",
		"grand_total",
		"rounded_total",
		"advance_paid",
		"per_billed",
	]);

	const refresh = settings.refresh;
	settings.refresh = function (listview) {
		if (refresh) refresh.apply(this, arguments);
		// The report and kanban views share these settings but have no such rows.
		if (listview.view_name !== "List") return;
		const orders = listview.data.filter((doc) => doc.docstatus === 1);
		sales_desk.order_invoices(orders.map((doc) => doc.name)).then((invoices) => {
			if (!invoices) return;
			for (const order of orders) {
				const pay = sales_desk.payment_state(order, invoices[order.name]);
				const $row = listview.$result
					.find(`.list-row-checkbox[data-name="${CSS.escape(order.name)}"]`)
					.closest(".list-row");
				$row.find(".sd-payment").remove();
				if (pay) $row.find(".list-subject").first().append(sales_desk.payment_pill(pay.state));
			}
		});
	};
})();
