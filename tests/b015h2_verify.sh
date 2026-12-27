#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
check(){ sha256sum -c MANIFEST.sha256; for n in $(seq -w 002 015); do sha256sum -c "evidence/B${n}_MANIFEST.sha256"; done; for n in B C D E E2 E3 F1 F2 F2R F3 G G2 H1 H2; do sha256sum -c "evidence/B015${n}_MANIFEST.sha256"; done; }
check
D=$(mktemp -d); trap 'rm -rf "$D"' EXIT
cp -a engine backends "$D/"
export RUSTFLAGS=-Dunsafe-code CARGO_TARGET_DIR="$D/target"
for mode in debug release; do
 flags=(); if [[ $mode == release ]]; then flags=(--release); fi
 cargo run --locked --offline "${flags[@]}" --manifest-path "$D/backends/cpu/Cargo.toml" --example b015h2 -- "$D/$mode.elf"
done
for op in 2 5 3 6; do cmp "$D/debug.elf.$op" "$D/release.elf.$op"; done
check
echo 'B015H2_ARITHMETIC: PASS'
