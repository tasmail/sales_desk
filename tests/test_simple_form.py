import csv
import re
from pathlib import Path

from sales_desk import hooks
from sales_desk.simple_form import FULL_FORM_KEY, KEY_FIELDS, boot_session

SALES_DOCUMENTS = {"Quotation", "Sales Order", "Delivery Note", "Sales Invoice"}
SCRIPT = Path(hooks.__file__).parent / "public" / "js" / "simple_form.js"


def test_the_four_sales_documents_have_key_fields_with_the_items_and_the_total():
	assert set(KEY_FIELDS) == SALES_DOCUMENTS
	for fields in KEY_FIELDS.values():
		assert {"items", "grand_total"} <= set(fields)
		assert len(fields) == len(set(fields))


def test_the_session_carries_the_key_fields():
	bootinfo = {}
	boot_session(bootinfo)
	assert bootinfo["sales_desk"] == {"key_fields": KEY_FIELDS, "full_form_key": FULL_FORM_KEY}


def test_the_script_is_loaded_on_the_four_documents_with_the_session_hook():
	assert hooks.boot_session == "sales_desk.simple_form.boot_session"
	assert set(hooks.doctype_js) == SALES_DOCUMENTS
	for scripts in hooks.doctype_js.values():
		assert "public/js/simple_form.js" in scripts


def test_every_text_of_the_script_is_translated():
	path = Path(hooks.__file__).parent / "translations" / "uk.csv"
	translated = {row[0] for row in csv.reader(path.open(encoding="utf-8"))}
	texts = set(re.findall(r'__\("([^"]+)"', SCRIPT.read_text(encoding="utf-8")))
	assert texts and texts <= translated, texts - translated
