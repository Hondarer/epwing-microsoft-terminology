#!/usr/bin/env python3
import xml.etree.ElementTree as ET
import json, sys, os

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TBX  = os.path.join(BASE, "input", "JAPANESE.tbx")
OUT  = os.path.join(BASE, "intermediate", "terminology.json")

XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"

def extract_entry(elem):
    en_id = ja_id = en_text = ja_text = definition = en_pos = ja_pos = None
    entry_id = elem.get("id", "")
    parts = entry_id.split("_")
    if len(parts) >= 3:
        en_id, ja_id = parts[-2], parts[-1]

    for langset in elem.findall("langSet"):
        lang = langset.get(XML_LANG, "")
        term_elem = langset.find(".//term")
        term_text = term_elem.text.strip() if term_elem is not None and term_elem.text else ""
        pos_elem = langset.find(".//termNote[@type='partOfSpeech']")
        pos = pos_elem.text.strip() if pos_elem is not None and pos_elem.text else ""
        if lang == "en-US":
            en_text = term_text
            en_pos = pos
            def_elem = langset.find(".//descrip[@type='definition']")
            if def_elem is not None and def_elem.text:
                definition = def_elem.text.strip()
        elif lang == "ja":
            ja_text = term_text
            ja_pos = pos

    return en_id, ja_id, en_text, ja_text, definition, en_pos, ja_pos

def main():
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    en_entries = {}
    ja_entries = {}
    count = 0
    for event, elem in ET.iterparse(TBX, events=("end",)):
        if elem.tag != "termEntry":
            continue
        en_id, ja_id, en_text, ja_text, definition, en_pos, ja_pos = extract_entry(elem)
        elem.clear()
        if not en_id or not ja_id or not en_text or not ja_text:
            continue
        if en_id not in en_entries:
            en_entries[en_id] = {"text": en_text, "pos": en_pos or "",
                                  "definition": definition or "", "ja_ids": []}
        if ja_id not in en_entries[en_id]["ja_ids"]:
            en_entries[en_id]["ja_ids"].append(ja_id)
        if definition and not en_entries[en_id]["definition"]:
            en_entries[en_id]["definition"] = definition
        if ja_id not in ja_entries:
            ja_entries[ja_id] = {"text": ja_text, "pos": ja_pos or "", "en_ids": []}
        if en_id not in ja_entries[ja_id]["en_ids"]:
            ja_entries[ja_id]["en_ids"].append(en_id)
        count += 1
        if count % 5000 == 0:
            print("  {} entries...".format(count), file=sys.stderr)

    with open(OUT, "w", encoding="utf-8") as f:
        json.dump({"en_entries": en_entries, "ja_entries": ja_entries},
                  f, ensure_ascii=False, indent=2)
    print("Done. en={}, ja={}".format(len(en_entries), len(ja_entries)), file=sys.stderr)

if __name__ == "__main__":
    main()
