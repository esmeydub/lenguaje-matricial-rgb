#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
check(){ sha256sum -c MANIFEST.sha256; for n in $(seq -w 002 015); do sha256sum -c "evidence/B${n}_MANIFEST.sha256"; done; for n in B C D E E2 E3 F1 F2 F2R F3 G G2 H1 H2 H3A H3B H3B2 I1 I2 I3 I3B I4; do sha256sum -c "evidence/B015${n}_MANIFEST.sha256"; done; }
check
D=$(mktemp -d); trap 'rm -rf "$D"' EXIT
cp -a engine backends "$D/"
export RUSTFLAGS=-Dunsafe-code CARGO_TARGET_DIR="$D/target"
for mode in debug release; do
 flags=(); if [[ $mode == release ]]; then flags=(--release); fi
 cargo run --locked --offline "${flags[@]}" --manifest-path "$D/backends/cpu/Cargo.toml" --example b015i4 -- "$D/$mode.elf" | tee "$D/$mode.log"
done
cmp "$D/debug.elf" "$D/release.elf"
cmp "$D/debug.elf.mrg" "$D/release.elf.mrg"
mkdir -p "$PWD/evidence"
# samples remain in isolated directory until verification finishes
cmp "$D/debug.log" "$D/release.log"
check
echo 'B015I4_NATIVE_VERIFY: PASS'
