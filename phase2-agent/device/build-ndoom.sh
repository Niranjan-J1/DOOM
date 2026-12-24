#!/usr/bin/env bash
# Build nDoom from this repo. Run inside WSL (or via: wsl -d Ubuntu-24.04 -- bash -ic '<path>/build-ndoom.sh')
# Output: <repo>/build/ndoom_repo.tns
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(cd "$HERE/../.." && pwd)"
SRC="$HERE/ndoom/source"
OUT="$REPO/build"

command -v nspire-gcc >/dev/null || { echo "nspire-gcc not on PATH (run setup-sdk.sh, open a new shell)"; exit 1; }
for h in agent_net_weights.h agent_net_golden.h; do
  [ -f "$SRC/$h" ] || { echo "missing $SRC/$h: generate it with tools/export_c.py on the cluster and scp it here (D-025)"; exit 1; }
done
cd "$SRC"
make clean >/dev/null
make -j"$(nproc)" "$@"
mkdir -p "$OUT"
cp ndoom.tns "$OUT/ndoom_repo.tns"
ls -la "$OUT/ndoom_repo.tns"
echo "BUILD OK -> $OUT/ndoom_repo.tns"
