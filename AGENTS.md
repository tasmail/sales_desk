# AGENTS.md

Rules for AI coding agents and humans working in this repository. The plan of the app is the "Sales Desk" work packages
of `docs/ua-reference/round-2-plan.md` and section 4 of `docs/ua-reference/round-1-analysis.md` in
`tasmail/erpnext-infra`; the rules of that repository's `AGENTS.md` and its `docs/new-app-checklist.md` apply here too.

## Scope

A generic convenience layer over the standard ERPNext sales documents (Quotation, Sales Order, Delivery Note, Sales
Invoice): workspace, list and print settings, a catalog dialog, a simplified form with an order summary; and, by the
owner's decision, a working start (key figures, counters, actions) on top of the stock Home workspace. It has no
DocType and no client-specific code. Do not add a feature, a setting or an endpoint beyond the plan without the
owner's word.

## How work is done

1. Implementation on a branch, one step per pull request.
2. The pull request is reviewed on its exact head by an independent reviewer; a later commit needs a new review.
3. **Merge** only on the owner's command, only the reviewed head, after checking the PR state and CI.
4. **Deploy** only on the owner's explicit command, QA before production.

Nothing is pushed to `main`; check a PR with `gh pr view <n> --json state,headRefName` before touching it.

## Rules

- **English everywhere** in the repository. No AI attribution, no `Co-Authored-By`, no session links, no model names.
- **Never overwrite a site owner's choice.** A setting the app ships is applied only where the site has none of its own,
  and the site owner can change or reset it in the standard screens. Settings are applied once, in `after_install`, never
  in `after_migrate` (that would undo a "Reset to Defaults"); so a print default for `ua_documents` installed later
  is not applied automatically.
- Customer texts carry no technical detail. **Do not claim what is not true** in the README or any text.

## Code conventions

- Frappe v15 and ERPNext v15 only, flit, Python `>=3.10`; `dependencies = []` in `pyproject.toml`; optional apps are
  checked with `frappe.get_installed_apps()` and never imported.
- **Tabs**, line length 110 (`ruff format`). Commit messages: one imperative English sentence.
- Logic that needs no Frappe is unit-tested without a bench; the Frappe files stay thin, are omitted from the coverage
  gate and run in the integration job of CI.
