#!/usr/bin/env bash
# Build nDoom from this repo. Run inside WSL (or via: wsl -d Ubuntu-24.04 -- bash -ic '<path>/build-ndoom.sh')
# Output: <repo>/build/ndoom_repo.tns
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(cd "$HERE/../.." && pwd)"
SRC="$HERE/ndoom/source"
OUT="$REPO/build"

command -v nspire-gcc >/dev/null || { echo "nspire-gcc not on PATH (run setup-sdk.sh, open a new shell)"; exit 1; }
cd "$SRC"
make clean >/dev/null
make -j"$(nproc)" "$@"
mkdir -p "$OUT"
cp ndoom.tns "$OUT/ndoom_repo.tns"
ls -la "$OUT/ndoom_repo.tns"
echo "BUILD OK -> $OUT/ndoom_repo.tns"
