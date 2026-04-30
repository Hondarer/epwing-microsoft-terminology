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


def append_definition(lines, definition):
    if not definition:
        return

    parts = [part.strip() for part in definition.splitlines() if part.strip()]
    if not parts:
        return

    for part in parts:
        lines.append("  {}\n".format(part))


def append_translations(lines, texts):
    for text in texts:
        lines.append("  → {}\n".format(text))


def first_definition_from_en_ids(en_entries, en_ids):
    seen = set()
    for en_id in en_ids:
        if en_id not in en_entries:
            continue
        definition = sanitize(en_entries[en_id].get("definition", "")).strip()
        if definition and definition not in seen:
            return definition
    return ""


def glossary_sort_key(entry):
    return (entry["heading"].lower(), entry["tag"])

def gen_glossary_fp(en_entries, ja_entries):
    """和英・英和を統合した glossary.fp を生成する。"""
    entries = []
    for en_id, en in en_entries.items():
        entries.append({
            "heading": display_glossary_heading(en["text"], en.get("pos", ""), "英"),
            "tag": "en:{}".format(en_id),
            "definition": sanitize(en.get("definition", "")),
            "links": [
                ("ja:{}".format(ja_id), sanitize(ja_entries[ja_id]["text"]))
                for ja_id in en["ja_ids"] if ja_id in ja_entries
            ],
        })

    for ja_id, ja in ja_entries.items():
        entries.append({
            "heading": display_glossary_heading(ja["text"], ja.get("pos", ""), "和"),
            "tag": "ja:{}".format(ja_id),
            "definition": first_definition_from_en_ids(en_entries, ja["en_ids"]),
            "links": [
                ("en:{}".format(en_id), sanitize(en_entries[en_id]["text"]))
                for en_id in ja["en_ids"] if en_id in en_entries
            ],
        })

    for entry in entries:
        seen = set()
        unique_links = []
        for target_tag, label in entry["links"]:
            if target_tag == entry["tag"]:
                continue
            signature = (target_tag, label)
            if signature in seen:
                continue
            seen.add(signature)
            unique_links.append((target_tag, label))
        entry["links"] = unique_links

    entries.sort(key=glossary_sort_key)

    lines = []
    for entry in entries:
        lines.append("= {}\n".format(entry["heading"]))
        lines.append("@ID:{}\n".format(entry["tag"]))
        append_definition(lines, entry["definition"])
        for target_tag, label in entry["links"]:
            lines.append("  @LINK:{}\t{}\n".format(target_tag, label))
        lines.append("\n")

    write_eucjp(GLOSSARY_FP, lines)
    print("glossary.fp: {} entries".format(len(entries)), file=sys.stderr)


def main():
    os.makedirs(os.path.dirname(EN2JA_FP), exist_ok=True)
    with open(GLOSSARY, encoding="utf-8") as f:
        data = json.load(f)

    en_entries = data["en_entries"]
    ja_entries = data["ja_entries"]

    # en2ja.fp
    lines = []
    for en_id, en in sorted(en_entries.items(), key=lambda x: (display_heading(x[1]["text"], x[1].get("pos", "")).lower(), x[0])):
        heading = display_heading(en["text"], en.get("pos", ""))
        ja_texts = [sanitize(ja_entries[jid]["text"])
                    for jid in en["ja_ids"] if jid in ja_entries]
        definition = sanitize(en.get("definition", ""))
        lines.append("= {}\n".format(heading))
        append_definition(lines, definition)
        append_translations(lines, ja_texts)
        lines.append("\n")
    write_eucjp(EN2JA_FP, lines)
    print("en2ja.fp: {} entries".format(len(en_entries)), file=sys.stderr)

    # ja2en.fp
    lines = []
    for ja_id, ja in sorted(ja_entries.items(), key=lambda x: (display_heading(x[1]["text"], x[1].get("pos", "")).lower(), x[0])):
        heading = display_heading(ja["text"], ja.get("pos", ""))
        en_texts = [sanitize(en_entries[eid]["text"])
                    for eid in ja["en_ids"] if eid in en_entries]
        definition = first_definition_from_en_ids(en_entries, ja["en_ids"])
        lines.append("= {}\n".format(heading))
        append_definition(lines, definition)
        append_translations(lines, en_texts)
        lines.append("\n")
    write_eucjp(JA2EN_FP, lines)
    print("ja2en.fp: {} entries".format(len(ja_entries)), file=sys.stderr)

    gen_glossary_fp(en_entries, ja_entries)

    # Makefile.fp (不使用だが残す)
    with open(MAKEFILE, "w", encoding="ascii") as f:
        f.write("# Generated by 02_gen_fp.py -- see scripts/03_build_epwing.sh for build\n")

    print("Done.", file=sys.stderr)

if __name__ == "__main__":
    main()
