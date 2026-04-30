#!/bin/bash
# Install EB Library 4.4.3 (includes ebzip) to local/ — no sudo required.
set -e

BASE="$(cd "$(dirname "$0")/.." && pwd)"
LOCAL="$BASE/local"

if [ -f "$LOCAL/bin/ebzip" ]; then
    echo "ebzip already installed at $LOCAL/bin/ebzip"
    "$LOCAL/bin/ebzip" --version | head -1
    exit 0
fi

BUILDTMP="$BASE/.build_tmp"
mkdir -p "$BUILDTMP"
cd "$BUILDTMP"

echo "Downloading EB Library 4.4.3 from Debian mirror..."
wget -q "https://deb.debian.org/debian/pool/main/e/eb/eb_4.4.3.orig.tar.bz2" \
     -O eb_4.4.3.orig.tar.bz2

tar xjf eb_4.4.3.orig.tar.bz2
cd eb-4.4.3

./configure --prefix="$LOCAL"
make -j"$(nproc)"
make install

echo "EB Library setup done."
"$LOCAL/bin/ebzip" --version | head -1
