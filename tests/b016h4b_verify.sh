#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
check(){ sha256sum -c MANIFEST.sha256; for n in $(seq -w 002 015); do sha256sum -c "evidence/B${n}_MANIFEST.sha256"; done; for n in B C D E E2 E3 F1 F2 F2R F3 G G2 H1 H2 H3A H3B H3B2 I1 I2 I3 I3B I4 I5; do sha256sum -c "evidence/B015${n}_MANIFEST.sha256"; done; sha256sum -c evidence/B016A_MANIFEST.sha256; sha256sum -c evidence/B016B_MANIFEST.sha256; sha256sum -c evidence/B016C_MANIFEST.sha256; sha256sum -c evidence/B016D_MANIFEST.sha256; sha256sum -c evidence/B016E_MANIFEST.sha256; sha256sum -c evidence/B016F_MANIFEST.sha256; sha256sum -c evidence/B016G_MANIFEST.sha256; sha256sum -c evidence/B016H1_MANIFEST.sha256; sha256sum -c evidence/B016H2_MANIFEST.sha256; sha256sum -c evidence/B016H3_MANIFEST.sha256; sha256sum -c evidence/B016H4A_MANIFEST.sha256; sha256sum -c evidence/B016H4B_MANIFEST.sha256; }
check
D=$(mktemp -d); trap 'rm -rf "$D"' EXIT
cp -a engine backends "$D/"
export RUSTFLAGS=-Dunsafe-code CARGO_TARGET_DIR="$D/target"
for mode in debug release; do
 flags=(); if [[ $mode == release ]]; then flags=(--release); fi
 cargo run --locked --offline "${flags[@]}" --manifest-path "$D/backends/cpu/Cargo.toml" --example b016h4b -- "$D/$mode.S" | tee "$D/$mode.log"
 cc -O2 -Wall -Wextra -Werror tests/b016h4b_native.c tests/b016h4b_bridge.S "$D/$mode.S" -o "$D/$mode.bin"
 timeout 5 "$D/$mode.bin" | tee -a "$D/$mode.log"
done
cmp "$D/debug.log" "$D/release.log"
cmp "$D/debug.S" "$D/release.S"
check
echo 'B016H4B: PASS'
