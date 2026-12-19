// Copyright (c) 2026 Andrii Tkachenko. License: AGPL-3.0-or-later.
// The simplified form of Quotation, Sales Order, Delivery Note and Sales Invoice, and the summary card of a submitted
// Sales Order. The simplified view shows only the sections with a key field (`sales_desk/simple_form.py`), a custom field
// or an empty mandatory field, and hides a tab left without a section. "Full form" shows the stock form and remembers the
// choice for the user; "Simplified form" goes back. The two rules at the top need no Frappe and are tested with node.

(() => {
	const is_empty = (value) =>
		value === undefined || value === null || value === "" || (Array.isArray(value) && !value.length);

	// For each section ({ fields: [{ fieldname, reqd, is_custom_field }] }) whether the simplified view hides it: a section
	// stays when it holds a key field, a custom field (added by another app or the site, such as delivery fields) or, on
	// a draft, a mandatory field that is still empty.
	function hidden_sections(sections, key_fields, doc) {
		const draft = !doc.docstatus;
		return sections.map(
			(section) =>
				!section.fields.some(
					(df) =>
						key_fields.includes(df.fieldname) ||
						df.is_custom_field ||
						(draft && df.reqd && is_empty(doc[df.fieldname]))
				)
		);
	}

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
		module.exports = { hidden_sections, payment_state };
		return;
	}

	frappe.provide("sales_desk");
	// The file is loaded once per document type; register the four of them only once.
	if (sales_desk.simple_form_registered) return;
	sales_desk.simple_form_registered = true;

	const HIDE = "sd-simple-hide";
	frappe.dom.set_style(`.${HIDE} { display: none !important; }`, "sales-desk-simple-form");

	const config = () => frappe.boot.sales_desk || {};
	const is_simple = () => !cint(frappe.defaults.get_user_default(config().full_form_key));

	const STATES = {
		paid: { label: __("Fully paid"), color: "green" },
		partly: { label: __("Partly paid"), color: "orange" },
		unpaid: { label: __("Not paid yet"), color: "red" },
	};

	function apply(frm) {
		const key_fields = (config().key_fields || {})[frm.doctype];
		if (!key_fields || !frm.layout) return;
		const simple = is_simple();
		const sections = (frm.layout.sections || []).filter((s) => s.wrapper && s.wrapper.hasClass("form-section"));
		const hidden = simple
			? hidden_sections(
					sections.map((s) => ({ fields: s.fields_list.map((f) => f.df) })),
					key_fields,
					frm.doc
			  )
			: [];
		sections.forEach((s, i) => s.wrapper.toggleClass(HIDE, !!hidden[i]));

		const tabs = frm.layout.tabs || [];
		for (const tab of tabs) {
			const $sections = tab.wrapper.children(".form-section");
			const hide = simple && $sections.length > 0 && $sections.not(`.${HIDE}`).length === 0;
			tab.tab_link.toggleClass(HIDE, hide);
			tab.wrapper.toggleClass(HIDE, hide);
		}
		const active = tabs.find((tab) => tab.is_active());
		if (active && active.wrapper.hasClass(HIDE)) {
			const first = tabs.find((tab) => !tab.hidden && !tab.wrapper.hasClass(HIDE));
			first && first.set_active();
		}
	}

	function show(frm) {
		if (!(config().key_fields || {})[frm.doctype]) return;
		apply(frm);
		const simple = is_simple();
		frm.remove_custom_button(__("Full form"));
		frm.remove_custom_button(__("Simplified form"));
		frm.add_custom_button(simple ? __("Full form") : __("Simplified form"), () => switch_view(frm, simple));
		show_summary(frm);
	}

	function switch_view(frm, full) {
		frappe.defaults.set_user_default_local(config().full_form_key, full ? 1 : 0);
		frappe.xcall("sales_desk.api.set_full_form", { full: full ? 1 : 0 });
		show(frm);
	}

	function show_summary(frm) {
		frm.dashboard.parent.find(".sd-summary").remove();
		if (frm.doctype !== "Sales Order" || frm.doc.docstatus !== 1 || !is_simple()) return;
		const name = frm.doc.name;
		// Without the right to read invoices the payment cannot be judged: the card shows no payment then.
		const can_read = frappe.model.can_read("Sales Invoice");
		const invoices = can_read
			? frappe.db.get_list("Sales Invoice", {
					filters: [
						["Sales Invoice Item", "sales_order", "=", name],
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
					],
					limit: 500,
			  })
			: Promise.resolve([]);
		invoices.then((rows) => {
			if (frm.doc.name !== name || frm.doc.docstatus !== 1 || !is_simple()) return;
			// One row per invoice: the filter on the item table repeats an invoice for each of its rows.
			const unique = Object.values(Object.fromEntries((rows || []).map((row) => [row.name, row])));
			frm.dashboard.parent.find(".sd-summary").remove();
			const pay = can_read ? payment_state(frm.doc, unique) : null;
			frm.dashboard.add_section(card_html(frm, pay), __("Order summary"), "custom sd-summary");
			frm.dashboard.show();
		});
	}

	function card_html(frm, pay) {
		const doc = frm.doc;
		const cells = [[__("Order total"), format_currency(doc.rounded_total || doc.grand_total, doc.currency)]];
		if (pay) {
			const state = STATES[pay.state];
			cells.push([
				__("Payment of the order"),
				`<span class="indicator-pill ${state.color}">${state.label}</span>`,
			]);
		}
		// The advance is kept in the currency of the customer's account.
		cells.push([
			__("Paid in advance"),
			format_currency(doc.advance_paid, doc.party_account_currency || doc.currency),
		]);
		if (pay && pay.invoiced) {
			cells.push([__("Outstanding on invoices"), format_currency(pay.outstanding, doc.currency)]);
		}
		cells.push([
			__("Goods in the order"),
			__("{0} rows, quantity {1}", [(doc.items || []).length, format_number(doc.total_qty)]),
		]);
		cells.push([
			__("Delivered and billed"),
			__("Delivered {0}%, billed {1}%", [Math.floor(flt(doc.per_delivered)), Math.floor(flt(doc.per_billed))]),
		]);
		// Only with the delivery app that adds the waybill fields; no dependency on it.
		if (frm.fields_dict.np_waybill_number) cells.push([__("Delivery waybill"), waybill_html(doc)]);
		return `<div class="row">${cells
			.map(
				([label, value]) =>
					`<div class="col-sm-4 col-6 mb-3"><div class="text-muted small">${label}</div><div>${value}</div></div>`
			)
			.join("")}</div>`;
	}

	function waybill_html(doc) {
		if (!doc.np_waybill_number) return __("Not created yet");
		const number = frappe.utils.escape_html(doc.np_waybill_number);
		const status = doc.np_status ? ` (${frappe.utils.escape_html(doc.np_status)})` : "";
		const route = `/app/shipment?awb_number=${encodeURIComponent(doc.np_waybill_number)}`;
		return `<a href="${route}">${number}</a>${status}`;
	}

	["Quotation", "Sales Order", "Delivery Note", "Sales Invoice"].forEach((doctype) => {
		frappe.ui.form.on(doctype, {
			refresh: show,
			// Before the stock check of the mandatory fields: a section with an empty one is shown again.
			validate: apply,
		});
	});
})();
