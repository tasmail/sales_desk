# Changelog

## Unreleased

- ERPNext 16 Home: the standard blocks that repeat the app's part leave the page layout, the "New Sales Invoice"
  and "New Payment Entry" buttons and the "Orders to Deliver" and "Purchases to Receive" cards, together with the
  three system cards (users, error logs, failed scheduled jobs). Each stays on the page of its own section, its widget
  stays in the workspace, a block the site owner changed stays, and the uninstall lays them out again. Every other
  standard block stays, and the buttons and cards around the removed ones get the widths that fill the rows again
  (the two charts stand side by side; a width the site owner set stays). A site on ERPNext 15 is not changed.
- Frappe 16 Desk: the Sales Order list shows the customer, the status, the delivery date and the total without
  scrolling on a common screen (a width the user set by dragging a column stays; no column is hidden), and on a phone
  its cards fit the screen, with the payment under the amount and the status. After the login ERPNext opens with its
  Home page, where the site has chosen no default app (System Settings, "Default App"). A site on Frappe 15 is not
  changed. Shorter Ukrainian labels on Home ("Нова закупівля", "Замовлення", "{} відвантажити"), so they are not cut.
- Frappe 16 Desk: the Item list gets a wider name column, so item names are not cut short (no column is hidden; a
  width the site set itself stays; a site on Frappe 15 is not changed), and the Home page shows the stock value card once, the standard one of ERPNext 16.

- A working start on top of the standard Home page, which keeps all its own content: create buttons, the key figures
  of sales, money, purchases and stock, counters of what needs attention and a monthly sales chart. A site that has
  the earlier Home part gets the draft invoices counter that opens the list of drafts and loses the links to the
  module pages, unless the site owner changed them.
- The sales part on top of the standard Selling page, which keeps all its own content: create buttons, sales figures,
  a weekly sales chart and list shortcuts with counters. A site with the earlier separate "Sales Desk" pages loses them,
  and the Selling page is shown to every role again unless the site set its own roles on it.
- Sales lists: the payment of each submitted order in the Sales Order list, and filters by status and dates on the
  Sales Order, Delivery Note and Sales Invoice lists.
- A simplified form of the four sales documents, on for every user, and an order
  summary on a submitted sales order: total, payment, advance, outstanding, goods, delivery and billing, waybill.
- A catalog window on the item table of quotations, sales orders, delivery notes and sales invoices: search, item
  group tree, price list, stock per warehouse and "In stock only".
- Payment Entry list: the accounts in the list and the reference number as a filter.
- The Ukrainian print formats of `ua_documents` become the default of Sales Invoice, Sales Order and Delivery Note
  where the site has no default of its own.
- The app skeleton for ERPNext version 15: licence, CI and tests.
