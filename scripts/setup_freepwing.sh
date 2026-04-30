#!/bin/bash
# FreePWING 1.5 をワークスペース内の local/ にビルド・インストール
set -e

BASE="$(cd "$(dirname "$0")/.." && pwd)"
LOCAL="$BASE/local"

if [ -f "$LOCAL/bin/fpwmake" ]; then
    echo "fpwmake already installed at $LOCAL/bin/fpwmake"
    "$LOCAL/bin/fpwmake" --version || true
    exit 0
fi

BUILDTMP="$BASE/.build_tmp"
mkdir -p "$BUILDTMP"
cd "$BUILDTMP"

echo "Downloading FreePWING 1.5 from Debian mirror..."
wget -q "https://deb.debian.org/debian/pool/main/f/freepwing/freepwing_1.5.orig.tar.gz" \
     -O freepwing_1.5.orig.tar.gz

tar xzf freepwing_1.5.orig.tar.gz
cd freepwing-1.5.orig

./configure --prefix="$LOCAL" --libexecdir="$LOCAL/lib" \
            --with-perllibdir="$LOCAL/lib/perl5"
make
make install

echo "FreePWING setup done."
"$LOCAL/bin/fpwmake" --version || true
