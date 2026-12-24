"""The app's part of a stock ERPNext workspace, as plain data (no Frappe import), so that unit tests can check it.

Frappe v15 cannot extend a standard workspace declaratively, so the app adds its rows and blocks to the stock record on
install and after every migrate (an ERPNext upgrade that ships a new version of the workspace replaces the record).
The app's set is added, at the top of the page, only when the page has none of its blocks (a fresh install, or a
record ERPNext has just replaced); a page that has any of them is left alone, so a site owner who removes or changes
some of the app's blocks keeps that. A widget the page shows itself is not shown a second time by the app (the Home of
ERPNext 16 has the stock value card). A part may also name stock blocks that it replaces (the Home of ERPNext 16
repeats some of the app's figures and buttons): such a block leaves the page layout only while it is exactly as
shipped and the app's block that repeats it is on the page, its widget row stays in the workspace, and the uninstall
lays it out again. Once they are all off the page, the stock blocks around them get the widths that fill the rows
again (`resized`, again only a block exactly as shipped; the uninstall gives the shipped width back). Nothing else of the stock content and nothing of the site owner's is changed or removed. The
uninstall removes only what a part lists.
"""

import json
from dataclasses import dataclass


def shortcut(label, doctype, view="New", **extra):
	return {"type": "DocType", "doc_view": view, "label": label, "link_to": doctype, **extra}


def counter(label, doctype, color, fmt, stats_filter):
	"""A list shortcut that counts with `stats_filter` and opens the list with the same filter."""
	return shortcut(label, doctype, "List", color=color, format=fmt, stats_filter=json.dumps(stats_filter))


def link(label, url):
	return {"type": "URL", "label": label, "url": url}


def block(block_id, kind, col, **data):
	return {"id": block_id, "type": kind, "data": {**data, "col": col}}


def header(block_id, text):
	return block(block_id, "header", 12, text=f'<span class="h4"><b>{text}</b></span>')


def shown(page_block):
	"""What a block shows, whatever its id and width."""
	return page_block.get("type"), {k: v for k, v in (page_block.get("data") or {}).items() if k != "col"}


def missing_rows(rows, key, existing):
	"""The app's rows whose identifying value the workspace does not have yet."""
	return [row for row in rows if row[key] not in existing]


def row_filters(row, key):
	"""What identifies a row the app added: its key and, for a shortcut, what it opens."""
	return {field: row[field] for field in (key, "link_to", "doc_view", "url") if field in row}


@dataclass(frozen=True)
class Part:
	"""The rows and blocks the app adds to one stock workspace. The layout finds a widget by its label."""

	workspace: str
	shortcuts: tuple
	number_cards: tuple
	charts: tuple
	blocks: tuple
	replaced: tuple = ()  # (stock block as shipped, id of the app's block that repeats it or None), see `home`
	resized: tuple = ()  # (stock block as shipped, its width once no replaced block is on the page)

	@property
	def tables(self):
		"""Child table of the workspace: (row doctype, rows, the field that identifies a row)."""
		return {
			"shortcuts": ("Workspace Shortcut", self.shortcuts, "label"),
			"number_cards": ("Workspace Number Card", self.number_cards, "number_card_name"),
			"charts": ("Workspace Chart", self.charts, "chart_name"),
		}

	@property
	def block_ids(self):
		return {b["id"] for b in self.blocks}

	def with_blocks(self, content):
		"""The page content with the app's blocks on top, or None when the page has any of them already."""
		blocks = json.loads(content or "[]")
		if self.block_ids & {b.get("id") for b in blocks}:
			return None
		page = json.dumps(list(self.blocks) + blocks)
		page = self.without_repeats(page) or page
		return self.without_replaced(page) or page

	def without_replaced(self, content):
		"""The page content without the stock blocks the part replaces: only those left as shipped, and only while
		the app's block that repeats them is on the page. When none of them is left on the page, the blocks of
		`resized` that are still as shipped get their new width. None when nothing changes."""
		page = json.loads(content or "[]")
		ids = {b.get("id") for b in page}
		gone = [stock for stock, ours in self.replaced if ours is None or ours in ids]
		kept = [b for b in page if b not in gone]
		if self.replaced and not {stock["id"] for stock, _ours in self.replaced} & {
			b.get("id") for b in kept
		}:
			kept = swapped(kept, [(stock, wide(stock, col)) for stock, col in self.resized])
		return json.dumps(kept) if kept != page else None

	def with_replaced(self, content, shipped):
		"""The page content with the replaced stock blocks it lacks back where the `shipped` content has them (after
		the nearest shipped block before them that the page still has) and the resized ones at their shipped width;
		None when nothing is to put back."""
		before_all = json.loads(content or "[]")
		page = swapped(before_all, [(wide(stock, col), stock) for stock, col in self.resized])
		ids = [b.get("id") for b in page]
		order = [b.get("id") for b in json.loads(shipped or "[]")]
		for stock, _ours in self.replaced:
			if stock["id"] in ids or stock["id"] not in order:
				continue
			before = [i for i in order[: order.index(stock["id"])] if i in ids]
			at = ids.index(before[-1]) + 1 if before else 0
			page.insert(at, stock)
			ids.insert(at, stock["id"])
		return json.dumps(page) if page != before_all else None

	def without_repeats(self, content):
		"""The page content without the app's blocks, left as listed, that show a widget another block of the page
		shows too; None when it has none of them."""
		page = json.loads(content or "[]")
		others = [shown(b) for b in page if b.get("id") not in self.block_ids]
		kept = [b for b in page if b not in self.blocks or shown(b) not in others]
		return json.dumps(kept) if len(kept) != len(page) else None

	def without_blocks(self, content):
		"""The page content without the app's blocks, or None when it has none of them."""
		blocks = json.loads(content or "[]")
		kept = [b for b in blocks if b.get("id") not in self.block_ids]
		return json.dumps(kept) if len(kept) != len(blocks) else None


def wide(page_block, col):
	return {**page_block, "data": {**page_block["data"], "col": col}}


def swapped(page, pairs):
	"""The page blocks with each block that equals the first of a pair replaced by the second."""
	return [next((new for old, new in pairs if b == old), b) for b in page]


def without_unchanged(content, blocks):
	"""The page content without those of `blocks` it still has exactly as listed, or None when it has none of them."""
	page = json.loads(content or "[]")
	kept = [b for b in page if b not in blocks]
	return json.dumps(kept) if len(kept) != len(page) else None


def shortcut_names(content):
	"""The labels of the shortcuts the page lays out."""
	return {
		(b.get("data") or {}).get("shortcut_name")
		for b in json.loads(content or "[]")
		if b.get("type") == "shortcut"
	}
