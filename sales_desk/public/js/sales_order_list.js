// Copyright (c) 2026 Andrii Tkachenko. License: AGPL-3.0-or-later.
// The Sales Order list: each submitted order shows its payment, "Fully paid", "Partly paid" or "Not paid yet", by the
// rule of the order summary (`payment_state.js`), at the right end of the customer column; on a phone card of Frappe 16
// under the amount and the status. The standard status (delivery and billing) keeps its own column. The standard list
// settings stay; this only adds to them. The rule at the top needs no Frappe and is tested with node.

(() => {
	// Frappe 16 gives the columns without a width equal shares of a list that scrolls sideways: the customer name is
	// cut short and the total is off the screen. These are the widths of such columns; no column is hidden.
	const WIDTHS = { customer_name: 380, status_field: 130, delivery_date: 95 };

	// The widths for the columns of a list that have none of their own: the width of a field, or the one the user
	// set by dragging a column (the list settings), stays.
	function default_widths(columns, widths) {
		const defaults = {};
		for (const column of columns) {
			const fieldname = column.type === "Status" ? "status_field" : column.df && column.df.fieldname;
			if (widths[fieldname] && !parseInt(column.df && column.df.width)) defaults[fieldname] = widths[fieldname];
		}
		return defaults;
	}

	if (typeof frappe === "undefined") {
		module.exports = { WIDTHS, default_widths };
		return;
	}

	// The phone cards of Frappe 16 (only they have `.mobile-layout-line`) are laid out as a table as wide as its
	// longest row, which pushes the amount and the status of every card off the screen: this list is a block there,
	// and the right side of a card takes at most half of it.
	const cards = `.frappe-list .result-container .result:has(.mobile-layout-line):has(.list-row-checkbox[data-doctype="Sales Order"])`;
	// The pill keeps its full width and the customer name gives way to it with an ellipsis.
	frappe.dom.set_style(
		`.list-subject:has(> .sd-payment) > span:not(.select-like, .sd-payment) {
			flex-shrink: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
		}
		.list-subject > .sd-payment { flex-shrink: 0; margin-left: auto; }
		@media (max-width: 576px) {
			${cards} { display: block; }
			${cards} .list-row .level-right { max-width: 50%; }
			${cards} .level-right .level-item { min-width: 0; max-width: 100%; }
		}`,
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

	const onload = settings.onload;
	settings.onload = function (listview) {
		if (onload) onload.apply(this, arguments);
		// Only Frappe 16 has column widths, and its phone cards have no columns.
		if (!listview.column_max_widths || frappe.is_mobile()) return;
		Object.assign(listview.column_max_widths, default_widths(listview.columns, WIDTHS));
	};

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
				if (!pay) continue;
				// A phone card of Frappe 16 has the amount and the status on its right side: the payment joins them.
				const $card = listview.phone_card ? $row.find(".level-right .level-item.visible-xs") : $();
				($card.length ? $card : $row.find(".list-subject")).first().append(sales_desk.payment_pill(pay.state));
			}
		});
	};
})();
