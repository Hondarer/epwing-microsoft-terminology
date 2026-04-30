#!/bin/bash
# Compress EPWING HONMON files to .ebz format using ebzip (EB Library 4.4.3).
# Run after 03_build_epwing.sh.  Replaces HONMON with HONMON.ebz in-place.
set -e

BASE="$(cd "$(dirname "$0")/.." && pwd)"
LOCAL="$BASE/local"
export PATH="$LOCAL/bin:$PATH"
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

ebzip -f --output-directory "$OUT" "$OUT"

# Remove uncompressed originals left by ebzip (present when .ebz already existed)
find "$OUT" -name "HONMON" -not -name "*.ebz" -delete
normalize_gaiji_dirs

echo "Compression done."
find "$OUT" -name "HONMON.ebz" -exec ls -lh {} \;
