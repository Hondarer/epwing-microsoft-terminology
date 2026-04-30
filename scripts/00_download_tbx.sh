#!/bin/bash
# Download JAPANESE.tbx from Microsoft Terminology Collection.
set -e

BASE="$(cd "$(dirname "$0")/.." && pwd)"
OUT="$BASE/input/JAPANESE.tbx"
URL="https://download.microsoft.com/download/b/2/d/b2db7a7c-8d33-47f3-b2c1-ee5e6445cf45/MicrosoftTermCollection.zip"
TMPZIP="$BASE/.build_tmp/MicrosoftTermCollection.zip"

if [ -f "$OUT" ]; then
    echo "JAPANESE.tbx already exists at $OUT"
    exit 0
fi

mkdir -p "$(dirname "$OUT")" "$(dirname "$TMPZIP")"

echo "Downloading MicrosoftTermCollection.zip (approx 168MB)..."
curl -L --progress-bar "$URL" -o "$TMPZIP"

echo "Extracting JAPANESE.tbx..."
unzip -p "$TMPZIP" "JAPANESE.tbx" > "$OUT"

rm -f "$TMPZIP"

echo "Done: $OUT ($(wc -c < "$OUT") bytes)"
