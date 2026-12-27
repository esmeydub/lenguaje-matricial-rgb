#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
check(){ sha256sum -c MANIFEST.sha256; for n in $(seq -w 002 015); do sha256sum -c "evidence/B${n}_MANIFEST.sha256"; done; }
check
D=$(mktemp -d); trap 'rm -rf "$D"' EXIT
cp -a engine backends "$D/"
export RUSTFLAGS=-Dunsafe-code CARGO_TARGET_DIR="$D/target"
M="$D/backends/cpu/Cargo.toml"
for mode in debug release; do
 args=(); if [[ $mode == release ]]; then args+=(--release); fi
 cargo run --locked --offline "${args[@]}" --manifest-path "$M" --example b015a -- "$D" | tee "$D/$mode.log"
done
cmp <(grep '^B015A_DIGEST:' "$D/debug.log") <(grep '^B015A_DIGEST:' "$D/release.log")
grep -qx 'B015A_DIGEST: c34d9fc85f282827' "$D/release.log"
check
echo 'B015A_DIFFERENTIAL: PASS'
