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

def append_definition(lines, definition):
    if not definition:
        return

    parts = [part.strip() for part in definition.splitlines() if part.strip()]
    if not parts:
        return

    if len(parts) == 1:
        lines.append("  ({})\n".format(parts[0]))
        return

    lines.append("  ({}\n".format(parts[0]))
    for part in parts[1:-1]:
        lines.append("  {}\n".format(part))
    lines.append("  {})\n".format(parts[-1]))

def gen_glossary_fp(en_entries, ja_entries):
    """和英・英和を統合した glossary.fp を生成する。
    同一見出しの EN/JA エントリはマージし、@LINK:TARGET 行で双方向リンクを表現する。
    FreePWING の add_entry_tag + add_reference_end がシングルパスでリンクを解決する。"""
    combined = {}  # heading -> {"pos": str, "links": [str], "definition": str}

    for en_id, en in en_entries.items():
        heading = sanitize(en["text"])
        links = [sanitize(ja_entries[jid]["text"])
                 for jid in en["ja_ids"] if jid in ja_entries]
        pos = sanitize(en.get("pos", ""))
        definition = sanitize(en.get("definition", ""))
        if heading not in combined:
            combined[heading] = {"pos": pos, "links": [], "definition": definition}
        else:
            if not combined[heading]["definition"] and definition:
                combined[heading]["definition"] = definition
        combined[heading]["links"].extend(links)

    for ja_id, ja in ja_entries.items():
        heading = sanitize(ja["text"])
        links = [sanitize(en_entries[eid]["text"])
                 for eid in ja["en_ids"] if eid in en_entries]
        pos = sanitize(ja.get("pos", ""))
        if heading not in combined:
            combined[heading] = {"pos": pos, "links": [], "definition": ""}
        elif not combined[heading]["pos"] and pos:
            combined[heading]["pos"] = pos
        combined[heading]["links"].extend(links)

    # 各エントリのリンクを重複排除し自己参照を除去
    for heading, entry in combined.items():
        seen = set()
        unique_links = []
        for link in entry["links"]:
            if link not in seen and link != heading:
                seen.add(link)
                unique_links.append(link)
        entry["links"] = unique_links

    all_entries = sorted(combined.items(), key=lambda kv: kv[0].lower())

    lines = []
    for heading, entry in all_entries:
        lines.append("= {}\n".format(heading))
        if entry["pos"]:
            lines.append("[{}]\n".format(entry["pos"]))
        for link in entry["links"]:
            lines.append("  @LINK:{}\n".format(link))
        append_definition(lines, entry["definition"])
        lines.append("\n")

    write_eucjp(GLOSSARY_FP, lines)
    print("glossary.fp: {} entries".format(len(all_entries)), file=sys.stderr)


def main():
    os.makedirs(os.path.dirname(EN2JA_FP), exist_ok=True)
    with open(GLOSSARY, encoding="utf-8") as f:
        data = json.load(f)

    en_entries = data["en_entries"]
    ja_entries = data["ja_entries"]

    # en2ja.fp
    lines = []
    for en_id, en in sorted(en_entries.items(), key=lambda x: x[1]["text"].lower()):
        heading = sanitize(en["text"])
        ja_texts = [sanitize(ja_entries[jid]["text"])
                    for jid in en["ja_ids"] if jid in ja_entries]
        pos = sanitize(en.get("pos", ""))
        definition = sanitize(en.get("definition", ""))
        lines.append("= {}\n".format(heading))
        if pos:
            lines.append("[{}]\n".format(pos))
        for i, jt in enumerate(ja_texts, 1):
            prefix = "  {}. ".format(i) if len(ja_texts) > 1 else "  "
            lines.append("{}{}\n".format(prefix, jt))
        append_definition(lines, definition)
        lines.append("\n")
    write_eucjp(EN2JA_FP, lines)
    print("en2ja.fp: {} entries".format(len(en_entries)), file=sys.stderr)

    # ja2en.fp
    lines = []
    for ja_id, ja in sorted(ja_entries.items(), key=lambda x: x[1]["text"]):
        heading = sanitize(ja["text"])
        en_texts = [sanitize(en_entries[eid]["text"])
                    for eid in ja["en_ids"] if eid in en_entries]
        pos = sanitize(ja.get("pos", ""))
        lines.append("= {}\n".format(heading))
        if pos:
            lines.append("[{}]\n".format(pos))
        for et in en_texts:
            lines.append("  {}\n".format(et))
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
