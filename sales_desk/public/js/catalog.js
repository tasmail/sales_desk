// Copyright (c) 2026 Andrii Tkachenko. License: AGPL-3.0-or-later.
// The catalog dialog: a "Catalog" button on the item table of Quotation, Sales Order, Delivery Note and Sales Invoice.
// It lists the sales items with the price of a price list and the stock of a warehouse, and adds the chosen ones to
// the table the way the stock "Add Multiple" does (an existing row gets the new qty, a new item a new row).

frappe.provide("sales_desk");

sales_desk.STATES = {
	none: { label: __("No stock"), color: "red" },
	low: { label: __("Low stock"), color: "orange" },
	enough: { label: __("Enough stock"), color: "green" },
};

sales_desk.CatalogDialog = class {
	constructor(frm) {
		this.frm = frm;
		this.chosen = {}; // item code -> qty, kept while the user searches and filters
		this.start = 0;
		this.make();
	}

	make() {
		const frm = this.frm;
		const refresh = () => this.load(true);
		this.dialog = new frappe.ui.Dialog({
			title: __("Catalog"),
			size: "extra-large",
			fields: [
				{
					fieldname: "txt",
					fieldtype: "Data",
					label: __("Search"),
					placeholder: __("Name, code or barcode"),
					change: refresh,
				},
				{ fieldtype: "Column Break" },
				{
					fieldname: "warehouse",
					fieldtype: "Link",
					options: "Warehouse",
					label: __("Warehouse"),
					placeholder: __("All warehouses"),
					default: frm.doc.set_warehouse || "",
					get_query: () => ({ filters: { company: frm.doc.company, is_group: 0 } }),
					change: refresh,
				},
				{ fieldtype: "Column Break" },
				{
					fieldname: "price_list",
					fieldtype: "Link",
					options: "Price List",
					label: __("Price List"),
					default: frm.doc.selling_price_list || "",
					get_query: () => ({ filters: { selling: 1, enabled: 1 } }),
					change: refresh,
				},
				{ fieldtype: "Column Break" },
				{
					fieldname: "in_stock_only",
					fieldtype: "Check",
					label: __("In stock only"),
					change: refresh,
				},
				{ fieldtype: "Section Break" },
				{ fieldname: "groups", fieldtype: "HTML" },
				{ fieldtype: "Column Break" },
				{ fieldname: "results", fieldtype: "HTML" },
			],
			primary_action_label: __("Add to document"),
			primary_action: () => this.add_to_document(),
		});
		this.$results = $('<div class="sd-catalog-results"></div>').appendTo(
			this.dialog.fields_dict.results.$wrapper
		);
		this.$more = $(`<button class="btn btn-default btn-xs mt-2">${__("More")}</button>`)
			.appendTo(this.dialog.fields_dict.results.$wrapper)
			.on("click", () => this.load(false))
			.hide();
		this.$results.on("input", "input.sd-qty", (e) => {
			const qty = flt(e.target.value);
			if (qty > 0) this.chosen[e.target.dataset.item] = qty;
			else delete this.chosen[e.target.dataset.item];
			this.update_primary_label();
		});
		this.dialog.show();
		this.make_group_tree();
		this.load(true);
	}

	make_group_tree() {
		// The stock Item Group tree; a click on a group shows its items and those of its subgroups.
		frappe.db.get_value("Item Group", { parent_item_group: ["is", "not set"] }, "name").then((r) => {
			const root = r.message && r.message.name;
			if (!root) return;
			new frappe.ui.Tree({
				parent: this.dialog.fields_dict.groups.$wrapper,
				label: __(root),
				root_value: root,
				expandable: true,
				with_skeleton: 0,
				method: "frappe.desk.treeview.get_children",
				args: { doctype: "Item Group" },
				on_click: (node) => {
					this.item_group = node.is_root ? null : node.data.value;
					this.load(true);
				},
			});
		});
	}

	load(reset) {
		if (reset) this.start = 0;
		const values = this.dialog.get_values(true);
		const request = (this.request = (this.request || 0) + 1);
		frappe
			.xcall("sales_desk.api.get_catalog_items", {
				txt: values.txt || "",
				item_group: this.item_group || null,
				warehouse: values.warehouse || null,
				price_list: values.price_list || null,
				in_stock_only: values.in_stock_only || 0,
				company: this.frm.doc.company || null,
				start: this.start,
				page_length: sales_desk.PAGE_LENGTH,
			})
			.then((items) => {
				if (request !== this.request) return; // a newer search or filter has been asked for
				if (reset) this.$results.empty();
				if (reset && !items.length) {
					this.$results.html(
						`<p class="text-muted">${__("No items found. Change the search or the filters.")}</p>`
					);
				}
				items.forEach((item) => this.$results.append(this.row_html(item)));
				this.start += items.length;
				this.$more.toggle(items.length === sales_desk.PAGE_LENGTH);
			});
	}

	row_html(item) {
		const esc = frappe.utils.escape_html;
		const price =
			item.price === null
				? ""
				: `${format_currency(item.price, item.currency || this.frm.doc.currency)}
					<span class="text-muted small">/ ${esc(__(item.price_uom))}</span>`;
		let stock = "";
		if (item.is_stock_item) {
			const state = sales_desk.STATES[item.state];
			stock = `<span class="indicator-pill ${state.color}">${state.label}</span>
				<span class="text-muted small">${__("Free {0}, reserved {1}, total {2}", [
					format_number(item.free),
					format_number(item.reserved),
					format_number(item.total),
				])}</span>`;
		}
		const name =
			item.item_name && item.item_name !== item.item_code
				? `${esc(item.item_name)} <span class="text-muted small">${esc(item.item_code)}</span>`
				: esc(item.item_code);
		return `<div class="d-flex flex-wrap align-items-center border-bottom py-2" style="gap: 8px">
			<div style="flex: 1 1 200px">${name}</div>
			<div style="flex: 0 0 auto">${stock}</div>
			<div class="text-right" style="flex: 0 0 120px">${price}</div>
			<input type="number" min="0" class="form-control input-xs sd-qty" style="width: 80px"
				placeholder="${__("Qty")}" data-item="${esc(item.item_code)}"
				value="${this.chosen[item.item_code] || ""}">
		</div>`;
	}

	update_primary_label() {
		const count = Object.keys(this.chosen).length;
		this.dialog.set_primary_action(
			count ? __("Add to document ({0})", [count]) : __("Add to document"),
			() => this.add_to_document()
		);
	}

	add_to_document() {
		const grid = this.frm.fields_dict.items.grid;
		const steps = Object.entries(this.chosen).map(([item_code, qty]) => () => {
			const rows = this.frm.doc.items || [];
			const existing = rows.find((d) => d.item_code === item_code);
			if (existing) return frappe.model.set_value(existing.doctype, existing.name, "qty", qty);
			// Fill the empty row of a new document before adding one.
			const row = rows.find((d) => !d.item_code) || grid.add_new_row();
			if (!row) return;
			return frappe.model.set_value(row.doctype, row.name, { item_code: item_code, qty: qty });
		});
		if (!steps.length) return;
		this.dialog.hide();
		frappe.run_serially(steps).then(() => this.frm.refresh_field("items"));
	}
};

sales_desk.PAGE_LENGTH = 20;

// The file is loaded once per document type; register the button for the four of them only once.
if (!sales_desk.catalog_registered) {
	sales_desk.catalog_registered = true;
	// With the extra button the buttons under the item table no longer fit in one line on a phone: let them wrap
	// instead of widening the page.
	frappe.dom.set_style(
		`.sd-catalog-grid .grid-footer > .flex, .sd-catalog-grid .grid-buttons { flex-wrap: wrap; row-gap: 8px; }`,
		"sales-desk-catalog"
	);
	["Quotation", "Sales Order", "Delivery Note", "Sales Invoice"].forEach((doctype) => {
		frappe.ui.form.on(doctype, {
			refresh(frm) {
				const grid = frm.fields_dict.items && frm.fields_dict.items.grid;
				if (!grid) return;
				const $btn = grid.add_custom_button(__("Catalog"), () => new sales_desk.CatalogDialog(frm));
				grid.wrapper.addClass("sd-catalog-grid");
				const can_add =
					frm.doc.docstatus === 0 &&
					!frm.doc.is_return &&
					grid.is_editable() &&
					!grid.cannot_add_rows &&
					!(grid.df && grid.df.cannot_add_rows);
				$btn.toggleClass("hidden", !can_add);
			},
		});
	});
}
