#!/bin/bash
# Build EPWING dictionary from .fp source files using FreePWING.
set -e

BASE="$(cd "$(dirname "$0")/.." && pwd)"
LOCAL="$BASE/local"
export PATH="$LOCAL/bin:$PATH"

PERLPATH="$LOCAL/lib/perl5"
CATDUMP="$LOCAL/lib/freepwing/catdump"
OUT="$BASE/dist/MS_TERMINOLOGY"

normalize_gaiji_dirs() {
    find "$OUT" -type d -name gaiji | while read -r dir; do
        local parent upper
        parent="$(dirname "$dir")"
        upper="$parent/GAIJI"

        if [ -d "$upper" ]; then
            find "$dir" -mindepth 1 -maxdepth 1 -exec mv -f {} "$upper/" \;
            rmdir "$dir"
        else
            mv "$dir" "$upper"
        fi
    done
}

copy_license_files() {
    cp "$BASE/LICENSE" "$OUT/LICENSE"
    cp "$BASE/input/LICENSE.TERMINOLOGY" "$OUT/LICENSE.TERMINOLOGY"
}

build_subbook() {
    local name="$1"       # e.g. "en2ja"
    local fp="$BASE/build/${name}.fp"
    local subdir="$BASE/build/${name}"
    local NAME
    NAME="$(echo "$name" | tr '[:lower:]' '[:upper:]')"

    rm -rf "$subdir/work"
    mkdir -p "$subdir/work"

    cat > "$subdir/Makefile" << MAKEOF
FPWPARSER    = $BASE/scripts/fpw_parser.pl
FPWPARSERFLAGS = $fp
PERLINCFLAGS = -I${PERLPATH}
include fpwutils.mk
MAKEOF

    cd "$subdir"
    fpwmake all
    echo "$name: honmon built ($(wc -c < honmon) bytes)"

    mkdir -p "$OUT/$NAME/DATA"
    cp honmon "$OUT/$NAME/DATA/HONMON"
    cd "$BASE"
}

build_glossary_subbook() {
    local fp="$BASE/build/glossary.fp"
    local subdir="$BASE/build/glossary"
    local NAME="GLOSSARY"

    rm -rf "$subdir/work"
    mkdir -p "$subdir/work"

    # fpw_parser_glossary.pl が add_entry_tag でシングルパスビルド。
    # fpwlink が全エントリ書き込み後に前向き/後ろ向き参照を解決する。
    cat > "$subdir/Makefile" << MAKEOF
FPWPARSER    = $BASE/scripts/fpw_parser_glossary.pl
FPWPARSERFLAGS = $fp
PERLINCFLAGS = -I${PERLPATH}
include fpwutils.mk
MAKEOF

    cd "$subdir"
    fpwmake all
    echo "glossary: honmon built ($(wc -c < honmon) bytes)"

    mkdir -p "$OUT/$NAME/DATA"
    cp honmon "$OUT/$NAME/DATA/HONMON"
    cd "$BASE"
}

mkdir -p "$OUT"

build_subbook en2ja
build_subbook ja2en
build_glossary_subbook

# Generate top-level CATALOGS binary using catdump.
# EPWING1 titles must be EUC-JP 2-byte (full-width) characters.
python3 - << PYEOF
import sys
lines = [
    "[Catalog]\n",
    "FileName   = catalogs\n",
    "Type       = EPWING1\n",
    "Books      = 3\n",
    "\n",
    "[Book]\n",
    "Title      = \"英和ＭＳ用語集\"\n",
    "BookType   = 6001\n",
    "Directory  = \"EN2JA\"\n",
    "\n",
    "[Book]\n",
    "Title      = \"和英ＭＳ用語集\"\n",
    "BookType   = 6001\n",
    "Directory  = \"JA2EN\"\n",
    "\n",
    "[Book]\n",
    "Title      = \"ＭＳ用語集\"\n",
    "BookType   = 6001\n",
    "Directory  = \"GLOSSARY\"\n",
    "\n",
]
with open("$OUT/catalogs.txt", "w", encoding="euc-jp") as f:
    f.writelines(lines)
PYEOF

"$CATDUMP" -u "$OUT/catalogs.txt" "$OUT/CATALOGS"
rm -f "$OUT/catalogs.txt"
normalize_gaiji_dirs
copy_license_files

echo "EPWING built: $OUT"
ls -lh "$OUT"
ls -lh "$OUT/EN2JA/DATA/" "$OUT/JA2EN/DATA/" "$OUT/GLOSSARY/DATA/"
