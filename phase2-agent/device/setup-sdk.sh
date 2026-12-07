#!/usr/bin/env bash
# Bucket 2.1 — Install the Ndless SDK toolchain inside WSL Ubuntu.
# Run INSIDE WSL:  bash /mnt/c/Users/niran/Desktop/DOOM/phase2-agent/device/setup-sdk.sh
# Safe to re-run: the toolchain build resumes from its last successful step.
set -euo pipefail

NDLESS_DIR="$HOME/ndless"   # Linux filesystem (fast); NOT inside the DOOM repo

echo "== [1/5] Installing build dependencies (asks for your Linux password)"
sudo apt-get update
sudo apt-get install -y \
  build-essential binutils gcc g++ make git curl wget texinfo \
  libboost-program-options-dev libgmp-dev libmpc-dev libmpfr-dev \
  libtool-bin python3-dev zlib1g-dev bzip2 xz-utils \
  php-cli   # needed by ndless/src/tools/MakeSyscalls (not in the wiki's list)

echo "== [2/5] Cloning Ndless (with submodules) into $NDLESS_DIR"
if [ ! -d "$NDLESS_DIR/.git" ]; then
  git clone --recursive https://github.com/ndless-nspire/Ndless.git "$NDLESS_DIR"
else
  git -C "$NDLESS_DIR" submodule update --init --recursive
fi
echo "Ndless commit: $(git -C "$NDLESS_DIR" rev-parse HEAD)"

echo "== [3/5] Building the ARM toolchain (long: expect 30-90 min)"
cd "$NDLESS_DIR/ndless-sdk/toolchain"
PARALLEL="-j$(nproc)" ./build_toolchain.sh

echo "== [4/5] Adding SDK to PATH and building SDK tools"
LINE="export PATH=\"$NDLESS_DIR/ndless-sdk/toolchain/install/bin:$NDLESS_DIR/ndless-sdk/bin:\$PATH\""
grep -qxF "$LINE" "$HOME/.bashrc" || echo "$LINE" >> "$HOME/.bashrc"
export PATH="$NDLESS_DIR/ndless-sdk/toolchain/install/bin:$NDLESS_DIR/ndless-sdk/bin:$PATH"
cd "$NDLESS_DIR"
make -j"$(nproc)"

echo "== [5/5] Building sample: helloworld-sdl"
cd "$NDLESS_DIR/ndless-sdk/samples/helloworld-sdl"
make
ls -la ./*.tns

echo
echo "== Versions"
nspire-gcc --version | head -1
echo "Ndless commit: $(git -C "$NDLESS_DIR" rev-parse HEAD)"
echo "DONE: Bucket 2.1 toolchain build finished."
