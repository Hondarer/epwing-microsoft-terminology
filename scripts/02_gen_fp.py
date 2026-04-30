#!/usr/bin/env python3
import json, sys, os, unicodedata

BASE         = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GLOSSARY     = os.path.join(BASE, "intermediate", "terminology.json")
EN2JA_FP     = os.path.join(BASE, "build", "en2ja.fp")
JA2EN_FP     = os.path.join(BASE, "build", "ja2en.fp")
GLOSSARY_FP  = os.path.join(BASE, "build", "glossary.fp")
MAKEFILE     = os.path.join(BASE, "build", "Makefile.fp")

# EUC-JP 非対応文字 / JIS X 0212 文字の置換テーブル
# キーはすべて \u エスケープで記述 (ソース文字コード問題を回避)
SUBSTITUTIONS = {
    " ": " ",      # NO-BREAK SPACE
    "​": "",       # ZERO WIDTH SPACE
    "—": "--",     # EM DASH
    "–": "-",      # EN DASH
    " ": " ",      # NARROW NO-BREAK SPACE
    "～": "〜", # FULLWIDTH TILDE -> WAVE DASH (EUC-JP OK)
    "­": "",       # SOFT HYPHEN
    "‑": "-",      # NON-BREAKING HYPHEN
    "≥": ">=",     # GREATER-THAN OR EQUAL TO
    "·": "・", # MIDDLE DOT -> KATAKANA MIDDLE DOT (EUC-JP OK)
    "≤": "<=",     # LESS-THAN OR EQUAL TO
    "€": "EUR",    # EURO SIGN
    "－": "-",      # FULLWIDTH HYPHEN-MINUS
    "«": "<<",     # LEFT ANGLE QUOTATION MARK
    "ệ": "e",      # e + circumflex + dot below (Vietnamese)
    "ộ": "o",      # o + circumflex + dot below (Vietnamese)
    "½": "1/2",    # VULGAR FRACTION ONE HALF
    "»": ">>",     # RIGHT ANGLE QUOTATION MARK
    "‘": "'",      # LEFT SINGLE QUOTATION MARK
    "’": "'",      # RIGHT SINGLE QUOTATION MARK
    "“": '"',      # LEFT DOUBLE QUOTATION MARK
    "”": '"',      # RIGHT DOUBLE QUOTATION MARK
    "•": "-",      # BULLET
    "®": "(R)",    # REGISTERED SIGN
    "™": "(TM)",   # TRADE MARK SIGN
    # JIS X 0212 になるラテン拡張文字 (アクセント付き)
    "é": "e",      # e with acute
    "©": "(C)",    # COPYRIGHT SIGN
    "ç": "c",      # c with cedilla
    "á": "a",      # a with acute
    "ã": "a",      # a with tilde
    "ä": "a",      # a with diaeresis
    "ü": "u",      # u with diaeresis
    "ñ": "n",      # n with tilde
    "ß": "ss",     # LATIN SMALL LETTER SHARP S
    "¸": "",       # CEDILLA
    "í": "i",      # i with acute
    "ā": "a",      # a with macron
    "î": "i",      # i with circumflex
    "ó": "o",      # o with acute
    "ö": "o",      # o with diaeresis
    "ú": "u",      # u with acute
    "à": "a",      # a with grave
    "â": "a",      # a with circumflex
    "è": "e",      # e with grave
    "ê": "e",      # e with circumflex
    "ë": "e",      # e with diaeresis
    "ï": "i",      # i with diaeresis
    "ô": "o",      # o with circumflex
    "û": "u",      # u with circumflex
    "ý": "y",      # y with acute
    "ø": "o",      # o with stroke
    "å": "a",      # a with ring above
    "æ": "ae",     # ae ligature
    "œ": "oe",     # oe ligature
    "ð": "d",      # eth
    "þ": "th",     # thorn
    "ì": "i",      # i with grave
    "ò": "o",      # o with grave
    "ù": "u",      # u with grave
}

def sanitize(text):
    for src, dst in SUBSTITUTIONS.items():
        text = text.replace(src, dst)
    return text


POS_LABELS = {
    "Noun": "名詞",
    "ProperNoun": "固有名詞",
    "Verb": "動詞",
    "Adjective": "形容詞",
    "Adverb": "副詞",
    "Other": "その他",
}

def _strip_jis0212(text):
    """JIS X 0208 に含まれない 3バイトEUC-JP 文字をNFKD経由でASCII化する安全網"""
    result = []
    for ch in text:
        if ord(ch) <= 127:
            result.append(ch)
            continue
        try:
            enc = ch.encode("euc-jp")
            if len(enc) >= 1 and enc[0] == 0x8f:
                norm = unicodedata.normalize("NFKD", ch)
                fallback = norm.encode("ascii", errors="ignore").decode("ascii")
                result.append(fallback)
            else:
                result.append(ch)
        except (UnicodeEncodeError, UnicodeDecodeError):
            result.append("")
    return "".join(result)

def write_eucjp(path, lines):
    with open(path, "w", encoding="euc-jp", errors="replace") as f:
        f.writelines(_strip_jis0212(line) for line in lines)


def display_pos(pos):
    if not pos:
        return ""
    return POS_LABELS.get(pos, pos)


def display_heading(text, pos):
    text = sanitize(text)
    label = sanitize(display_pos(pos))
    if not label:
        return text
    return "{}《{}》".format(text, label)


def display_glossary_heading(text, pos, lang_label):
    text = sanitize(text)
    pos_label = sanitize(display_pos(pos))
    lang_label = sanitize(lang_label)

    if pos_label and lang_label:
        return "{}《{}, {}》".format(text, lang_label, pos_label)
    if lang_label:
        return "{}《{}》".format(text, lang_label)
    if pos_label:
        return "{}《{}》".format(text, pos_label)
    return text


def normalize_definition(definition):
    parts = [part.strip() for part in definition.splitlines() if part.strip()]
    return " ".join(parts)


def append_definition(lines, definition):
    definition = normalize_definition(definition)
    if not definition:
        return
    lines.append("  {}\n".format(definition))


def append_translations(lines, texts):
    for text in texts:
        lines.append("  → {}\n".format(text))


def append_synonyms_line(lines, synonyms):
    if not synonyms:
        return

    parts = []
    for target_tag, label in synonyms:
        parts.extend([target_tag, label])
    lines.append("  @SYN:\t{}\n".format("\t".join(parts)))


def first_definition_from_en_ids(en_entries, en_ids):
    seen = set()
    for en_id in en_ids:
        if en_id not in en_entries:
            continue
        definition = normalize_definition(sanitize(en_entries[en_id].get("definition", "")))
        if definition and definition not in seen:
            return definition
    return ""


def unique_preserve(items):
    seen = set()
    result = []
    for item in items:
        if item in seen:
            continue
        seen.add(item)
        result.append(item)
    return result


def add_raw_group_item(groups, heading, source_id, item):
    if heading not in groups:
        groups[heading] = {
            "heading": heading,
            "first_source_id": source_id,
            "items": [],
        }

    groups[heading]["items"].append(item)


def sorted_groups(groups):
    return sorted(
        groups.values(),
        key=lambda group: (group["heading"].lower(), group["first_source_id"]),
    )


def append_grouped_text_body(lines, items):
    if len(items) == 1:
        append_definition(lines, items[0]["definition"])
        append_synonyms_line(lines, items[0]["synonyms"])
        append_translations(lines, items[0]["translations"])
        return

    for idx, item in enumerate(items, 1):
        if item["definition"]:
            lines.append("  {}. {}\n".format(idx, item["definition"]))
        append_synonyms_line(lines, item["synonyms"])
        append_translations(lines, item["translations"])


def append_grouped_glossary_body(lines, items):
    if len(items) == 1:
        append_definition(lines, items[0]["definition"])
        append_synonyms_line(lines, items[0]["synonyms"])
        for target_tag, label in items[0]["links"]:
            lines.append("  @LINK:{}\t{}\n".format(target_tag, label))
        return

    for idx, item in enumerate(items, 1):
        if item["definition"]:
            lines.append("  {}. {}\n".format(idx, item["definition"]))
        append_synonyms_line(lines, item["synonyms"])
        for target_tag, label in item["links"]:
            lines.append("  @LINK:{}\t{}\n".format(target_tag, label))


def dedupe_rendered_items(items):
    seen = set()
    result = []
    for item in items:
        key = (
            item["definition"],
            tuple(item["synonyms"]),
            tuple(item["translations"]) if "translations" in item else tuple(item["links"]),
        )
        if key in seen:
            continue
        seen.add(key)
        result.append(item)
    return result


def collect_en_synonyms(en_id, ja_ids, ja_entries, en_entries, source_to_group_tag, current_group_tag):
    synonyms = []
    for ja_id in ja_ids:
        if ja_id not in ja_entries:
            continue
        for other_en_id in ja_entries[ja_id]["en_ids"]:
            if other_en_id not in en_entries:
                continue
            target_tag = source_to_group_tag[other_en_id]
            if target_tag == current_group_tag:
                continue
            synonyms.append((target_tag, sanitize(en_entries[other_en_id]["text"])))
    return unique_preserve(synonyms)


def collect_ja_synonyms(ja_id, en_ids, ja_entries, en_entries, source_to_group_tag, current_group_tag):
    synonyms = []
    for en_id in en_ids:
        if en_id not in en_entries:
            continue
        for other_ja_id in en_entries[en_id]["ja_ids"]:
            if other_ja_id not in ja_entries:
                continue
            target_tag = source_to_group_tag[other_ja_id]
            if target_tag == current_group_tag:
                continue
            synonyms.append((target_tag, sanitize(ja_entries[other_ja_id]["text"])))
    return unique_preserve(synonyms)


def gen_en2ja_fp(en_entries, ja_entries):
    groups = {}
    for en_id, en in en_entries.items():
        heading = display_heading(en["text"], en.get("pos", ""))
        definition = normalize_definition(sanitize(en.get("definition", "")))
        translations = unique_preserve([
            sanitize(ja_entries[jid]["text"])
            for jid in en["ja_ids"] if jid in ja_entries
        ])
        add_raw_group_item(
            groups,
            heading,
            en_id,
            {
                "source_id": en_id,
                "definition": definition,
                "translations": translations,
                "ja_ids": [jid for jid in en["ja_ids"] if jid in ja_entries],
            },
        )

    lines = []
    group_list = sorted_groups(groups)
    source_to_group_tag = {}
    for idx, group in enumerate(group_list):
        group["tag"] = "e{}".format(idx)
        for item in group["items"]:
            source_to_group_tag[item["source_id"]] = group["tag"]

    for group in group_list:
        rendered_items = []
        for item in group["items"]:
            rendered_items.append({
                "definition": item["definition"],
                "synonyms": collect_en_synonyms(
                    item["source_id"],
                    item["ja_ids"],
                    ja_entries,
                    en_entries,
                    source_to_group_tag,
                    group["tag"],
                ),
                "translations": item["translations"],
            })
        rendered_items = dedupe_rendered_items(rendered_items)

        lines.append("= {}\n".format(group["heading"]))
        lines.append("@ID:{}\n".format(group["tag"]))
        append_grouped_text_body(lines, rendered_items)
        lines.append("\n")

    write_eucjp(EN2JA_FP, lines)
    print("en2ja.fp: {} entries".format(len(group_list)), file=sys.stderr)
    return len(group_list)


def gen_ja2en_fp(en_entries, ja_entries):
    groups = {}
    for ja_id, ja in ja_entries.items():
        heading = display_heading(ja["text"], ja.get("pos", ""))
        definition = first_definition_from_en_ids(en_entries, ja["en_ids"])
        translations = unique_preserve([
            sanitize(en_entries[eid]["text"])
            for eid in ja["en_ids"] if eid in en_entries
        ])
        add_raw_group_item(
            groups,
            heading,
            ja_id,
            {
                "source_id": ja_id,
                "definition": definition,
                "translations": translations,
                "en_ids": [eid for eid in ja["en_ids"] if eid in en_entries],
            },
        )

    lines = []
    group_list = sorted_groups(groups)
    source_to_group_tag = {}
    for idx, group in enumerate(group_list):
        group["tag"] = "j{}".format(idx)
        for item in group["items"]:
            source_to_group_tag[item["source_id"]] = group["tag"]

    for group in group_list:
        rendered_items = []
        for item in group["items"]:
            rendered_items.append({
                "definition": item["definition"],
                "synonyms": collect_ja_synonyms(
                    item["source_id"],
                    item["en_ids"],
                    ja_entries,
                    en_entries,
                    source_to_group_tag,
                    group["tag"],
                ),
                "translations": item["translations"],
            })
        rendered_items = dedupe_rendered_items(rendered_items)

        lines.append("= {}\n".format(group["heading"]))
        lines.append("@ID:{}\n".format(group["tag"]))
        append_grouped_text_body(lines, rendered_items)
        lines.append("\n")

    write_eucjp(JA2EN_FP, lines)
    print("ja2en.fp: {} entries".format(len(group_list)), file=sys.stderr)
    return len(group_list)


def collect_glossary_groups(en_entries, ja_entries):
    groups = {}

    for en_id, en in en_entries.items():
        heading = display_glossary_heading(en["text"], en.get("pos", ""), "英")
        source_tag = "en:{}".format(en_id)
        if heading not in groups:
            groups[heading] = {
                "heading": heading,
                "first_source_id": source_tag,
                "source_tags": [],
                "raw_items": [],
            }

        groups[heading]["source_tags"].append(source_tag)
        groups[heading]["raw_items"].append({
            "source_tag": source_tag,
            "definition": normalize_definition(sanitize(en.get("definition", ""))),
            "ja_ids": [ja_id for ja_id in en["ja_ids"] if ja_id in ja_entries],
            "links": unique_preserve([
                ("ja:{}".format(ja_id), sanitize(ja_entries[ja_id]["text"]))
                for ja_id in en["ja_ids"] if ja_id in ja_entries
            ]),
        })

    for ja_id, ja in ja_entries.items():
        heading = display_glossary_heading(ja["text"], ja.get("pos", ""), "和")
        source_tag = "ja:{}".format(ja_id)
        if heading not in groups:
            groups[heading] = {
                "heading": heading,
                "first_source_id": source_tag,
                "source_tags": [],
                "raw_items": [],
            }

        groups[heading]["source_tags"].append(source_tag)
        groups[heading]["raw_items"].append({
            "source_tag": source_tag,
            "definition": first_definition_from_en_ids(en_entries, ja["en_ids"]),
            "en_ids": [en_id for en_id in ja["en_ids"] if en_id in en_entries],
            "links": unique_preserve([
                ("en:{}".format(en_id), sanitize(en_entries[en_id]["text"]))
                for en_id in ja["en_ids"] if en_id in en_entries
            ]),
        })

    return sorted_groups(groups)


def assign_glossary_group_tags(group_list):
    source_to_group_tag = {}
    for idx, group in enumerate(group_list):
        group["tag"] = "g{}".format(idx)
        for source_tag in group["source_tags"]:
            source_to_group_tag[source_tag] = group["tag"]
    return source_to_group_tag


def gen_glossary_fp(en_entries, ja_entries):
    """和英・英和を統合した glossary.fp を生成する。"""
    group_list = collect_glossary_groups(en_entries, ja_entries)
    source_to_group_tag = assign_glossary_group_tags(group_list)
    en_source_to_group_tag = {
        source_tag.split(":", 1)[1]: group_tag
        for source_tag, group_tag in source_to_group_tag.items()
        if source_tag.startswith("en:")
    }
    ja_source_to_group_tag = {
        source_tag.split(":", 1)[1]: group_tag
        for source_tag, group_tag in source_to_group_tag.items()
        if source_tag.startswith("ja:")
    }

    lines = []
    for group in group_list:
        items = []
        for raw_item in group["raw_items"]:
            if raw_item["source_tag"].startswith("en:"):
                source_id = raw_item["source_tag"].split(":", 1)[1]
                synonyms = collect_en_synonyms(
                    source_id,
                    raw_item["ja_ids"],
                    ja_entries,
                    en_entries,
                    en_source_to_group_tag,
                    group["tag"],
                )
            else:
                source_id = raw_item["source_tag"].split(":", 1)[1]
                synonyms = collect_ja_synonyms(
                    source_id,
                    raw_item["en_ids"],
                    ja_entries,
                    en_entries,
                    ja_source_to_group_tag,
                    group["tag"],
                )

            links = []
            for source_target_tag, label in raw_item["links"]:
                target_group_tag = source_to_group_tag[source_target_tag]
                links.append((target_group_tag, label))
            links = unique_preserve(links)

            items.append({
                "definition": raw_item["definition"],
                "synonyms": synonyms,
                "links": links,
            })
        items = dedupe_rendered_items(items)

        lines.append("= {}\n".format(group["heading"]))
        lines.append("@ID:{}\n".format(group["tag"]))
        append_grouped_glossary_body(lines, items)
        lines.append("\n")

    write_eucjp(GLOSSARY_FP, lines)
    print("glossary.fp: {} entries".format(len(group_list)), file=sys.stderr)
    return len(group_list)


def main():
    os.makedirs(os.path.dirname(EN2JA_FP), exist_ok=True)
    with open(GLOSSARY, encoding="utf-8") as f:
        data = json.load(f)

    en_entries = data["en_entries"]
    ja_entries = data["ja_entries"]

    gen_en2ja_fp(en_entries, ja_entries)
    gen_ja2en_fp(en_entries, ja_entries)
    gen_glossary_fp(en_entries, ja_entries)

    # Makefile.fp (不使用だが残す)
    with open(MAKEFILE, "w", encoding="ascii") as f:
        f.write("# Generated by 02_gen_fp.py -- see scripts/03_build_epwing.sh for build\n")

    print("Done.", file=sys.stderr)

if __name__ == "__main__":
    main()
