#!/bin/bash
# Compress EPWING HONMON files to .ebz format using ebzip (EB Library 4.4.3).
# Run after 03_build_epwing.sh.  Replaces HONMON with HONMON.ebz in-place.
set -e

BASE="$(cd "$(dirname "$0")/.." && pwd)"
LOCAL="$BASE/local"
export PATH="$LOCAL/bin:$PATH"
OUT="$BASE/dist/MS_TERMINOLOGY"

ebzip -f --output-directory "$OUT" "$OUT"

# Remove uncompressed originals left by ebzip (present when .ebz already existed)
find "$OUT" -name "HONMON" -not -name "*.ebz" -delete

echo "Compression done."
find "$OUT" -name "HONMON.ebz" -exec ls -lh {} \;
