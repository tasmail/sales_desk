import csv
import re
from pathlib import Path

from sales_desk import hooks
from sales_desk.simple_form import KEY_FIELDS, boot_session

SALES_DOCUMENTS = {"Quotation", "Sales Order", "Delivery Note", "Sales Invoice"}
SCRIPTS = [
	Path(hooks.__file__).parent / "public" / "js" / name for name in ("simple_form.js", "payment_state.js")
]


def test_the_four_sales_documents_have_key_fields_with_the_items_and_the_total():
	assert set(KEY_FIELDS) == SALES_DOCUMENTS
	for fields in KEY_FIELDS.values():
		assert {"items", "grand_total"} <= set(fields)
		assert len(fields) == len(set(fields))


def test_the_session_carries_the_key_fields():
	bootinfo = {}
	boot_session(bootinfo)
	assert bootinfo["sales_desk"] == {"key_fields": KEY_FIELDS}


def test_the_script_is_loaded_on_the_four_documents_with_the_session_hook():
	assert hooks.boot_session == "sales_desk.simple_form.boot_session"
	assert set(hooks.doctype_js) == SALES_DOCUMENTS
	for scripts in hooks.doctype_js.values():
		assert scripts.index("public/js/payment_state.js") < scripts.index("public/js/simple_form.js")


def test_the_order_list_loads_the_payment_rule_first():
	assert hooks.doctype_list_js == {
		"Sales Order": ["public/js/payment_state.js", "public/js/sales_order_list.js"]
	}


def test_every_text_of_the_script_is_translated():
	path = Path(hooks.__file__).parent / "translations" / "uk.csv"
	translated = {row[0] for row in csv.reader(path.open(encoding="utf-8"))}
	texts = {
		text
		for script in SCRIPTS
		for text in re.findall(r'__\("([^"]+)"', script.read_text(encoding="utf-8"))
	}
	assert texts and texts <= translated, texts - translated


def test_the_order_summary_is_not_drawn_into_the_hidden_connections_tab():
	# The form dashboard of a Sales Order lives in its Connections tab, which the simplified form hides.
	script = SCRIPTS[0].read_text(encoding="utf-8")
	assert "frm.dashboard" not in script
	assert "layout.tabs[0].wrapper" in script
