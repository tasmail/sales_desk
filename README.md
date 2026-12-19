# sales_desk

Sales Desk («Продажі») is a Frappe/ERPNext v15 app that makes everyday selling simpler: quotations, sales orders,
delivery notes and sales invoices. It is a convenience layer over the standard ERPNext sales documents: it adds no
document of its own and changes no standard flow.

## What it does

- **A compact "Sales Desk" workspace** in the Desk menu, with four groups: Documents (customers, quotations, sales
  orders, delivery notes, sales invoices), Goods (items, price lists, pricing rules), Reports (sales analytics, sales
  register, accounts receivable and its summary, gross profit) and Settings (customer groups, territories, sales
  persons, selling settings).
- **The standard Selling workspace stays.** On install it is shown only to users with the System Manager role; a
  Workspace Manager can show it to everyone again by removing that role in its settings. A site that has already set
  roles on it keeps them. Uninstalling the app clears its roles only when they are exactly System Manager. An ERPNext
  upgrade that ships a new version of that workspace may reset its roles, so it shows for everyone again; the app does
  not hide it a second time.
- **Payment Entry list:** the list shows the accounts the money moves from and to, and the cheque or reference number
  is a standard filter.
- **Ukrainian print formats by default**, when the `ua_documents` app is installed: the invoice for payment for Sales
  Invoice, the invoice for payment for an order for Sales Order and the delivery note («видаткова накладна») for
  Delivery Note.

Each list and print setting is applied once, on install, and only where the site has no setting of its own for it, so
a choice made in Customize Form is never overwritten; it can be changed or reset there, and a later update does not
bring it back. Because of that, the print defaults are not applied when `ua_documents` is installed after this app:
choose the default print format in Customize Form then. Uninstalling the app removes the settings it made.

## Requirements

- Frappe and ERPNext version 15. The app `ua_documents` is optional: without it no print format is changed.

## Setup

Install the app on the site.

## Licence

Copyright (c) 2026 Andrii Tkachenko. Licensed under the GNU AGPL-3.0-or-later. See `LICENSE`.
