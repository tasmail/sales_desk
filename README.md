# sales_desk

Sales Desk («Продажі») is a Frappe/ERPNext v15 app that makes everyday selling simpler: quotations, sales orders,
delivery notes and sales invoices. It is a convenience layer over the standard ERPNext sales documents: it adds no
document of its own and changes no standard flow.

## What it does

- **A "Sales Desk" home page** in the Desk menu: buttons to create an order, an invoice, a quotation or a customer;
  figures for the default company (sales this month and today, the unpaid amount, orders to deliver, overdue
  invoices), each opening the list behind it; a chart of sales by week; and shortcuts to the lists with a counter
  (orders in work, unpaid invoices, draft delivery notes, open quotations, active customers, items for sale). Each user
  sees only the parts and the documents the user may read.
- **A "Reference and Reports" page** under it, with four groups: Documents (customers, quotations, sales orders,
  delivery notes, sales invoices), Goods (items, price lists, pricing rules), Reports (sales analytics, sales register,
  accounts receivable and its summary, gross profit) and Settings (customer groups, territories, sales persons,
  selling settings).
- **A site's own edit of the "Sales Desk" page made before this update is replaced by the new home page**, as Frappe
  does with every standard page that an update changes.
- **The standard Selling workspace stays.** On install it is shown only to users with the System Manager role; a
  Workspace Manager can show it to everyone again by removing that role in its settings. A site that has already set
  roles on it keeps them. Uninstalling the app clears its roles only when they are exactly System Manager. An ERPNext
  upgrade that ships a new version of that workspace may reset its roles, so it shows for everyone again; the app does
  not hide it a second time.
- **Payment Entry list:** the list shows the accounts the money moves from and to, and the cheque or reference number
  is a standard filter.
- **Sales lists:** the Sales Order list shows next to the standard status (delivery and billing) the payment of each
  submitted order, "Fully paid", "Partly paid" or "Not paid yet", by the same rule as the order summary below and to
  the same users. The Delivery Note list keeps its standard billing status and the Sales Invoice list its standard
  payment status. New standard filters: the status and delivery date of a sales order, the date of a delivery note,
  the date and due date of a sales invoice.
- **Ukrainian print formats by default**, when the `ua_documents` app is installed: the invoice for payment for Sales
  Invoice, the invoice for payment for an order for Sales Order and the delivery note («видаткова накладна») for
  Delivery Note.
- **A catalog for choosing goods** on quotations, sales orders, delivery notes and sales invoices: the "Catalog"
  button under the item table opens a window with search by name, code or barcode, the item group tree, a price list
  and an "In stock only" switch. It opens with the warehouse of the document (or all warehouses) and shows for every
  item its price and its stock: "No stock", "Low stock" (free stock at or below the item's safety stock) or "Enough
  stock", with the free, reserved and total quantity. "All warehouses" means the warehouses of the document's company.
  Enter quantities and press "Add to document". Each user sees only the items, warehouses and price lists the user
  may see. The catalog shows the general price of an enabled selling price list and the unit it is for; prices for
  one customer or batch, pricing rules and a variant's price taken from its template are not shown, the document
  still applies them when the item is added. "In stock only" first reads the list of items in stock, which suits
  catalogs of usual size.
- **A simplified form** of quotations, sales orders, delivery notes and sales invoices, on for every user.
  It shows the customer, the warehouse, the items, the taxes and delivery and the totals (on a POS invoice also its
  payments) and hides the other sections and tabs. A section with a mandatory field that is still empty is always
  shown, and so is a section with a field added by another app or by the site (such as the Nova Poshta delivery
  fields). There is no switch to the standard form.
- **An order summary** on a submitted sales order in the simplified form: the order total, the payment ("Fully
  paid", "Partly paid" or "Not paid yet", from the advance and the invoices of the order), the advance, what is still
  outstanding on its invoices, the number of rows and the quantity, how much is delivered and billed and, when the
  Nova Poshta Delivery app is installed, the waybill with a link to its shipment. An invoice that covers several orders
  is counted in full for each of them. An order with a credit note is never shown as fully paid. The payment and what
  is outstanding are shown only to users who may read sales invoices, and only when the order, its customer account
  and its invoices are in one currency.

Each list and print setting is applied once, on install, and only where the site has no setting of its own for it, so
a choice made in Customize Form is never overwritten; it can be changed or reset there, and a later update does not
bring it back. The new sales list filters reach a site that installed the app before them once, with the update that
brings them, under the same rule. Because of that, the print defaults are not applied when `ua_documents` is installed after this app:
choose the default print format in Customize Form then. Uninstalling the app removes the settings it made.

## Requirements

- Frappe and ERPNext version 15. The app `ua_documents` is optional: without it no print format is changed. The app
  `foss_nova_poshta` is optional: without it the order summary has no waybill.

## Setup

Install the app on the site.

## Licence

Copyright (c) 2026 Andrii Tkachenko. Licensed under the GNU AGPL-3.0-or-later. See `LICENSE`.
