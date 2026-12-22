// Copyright (c) 2026 Andrii Tkachenko. License: AGPL-3.0-or-later.
// The Sales Order list: next to the standard status (delivery and billing) each submitted order shows its payment,
// "Fully paid", "Partly paid" or "Not paid yet", by the rule of the order summary (`payment_state.js`). The standard
// list settings stay; this only adds to them.

(() => {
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
				if (pay) $row.find(".indicator-pill").first().after(" ", sales_desk.payment_pill(pay.state));
			}
		});
	};
})();
