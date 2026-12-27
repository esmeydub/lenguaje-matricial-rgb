#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
check(){ sha256sum -c MANIFEST.sha256; for n in $(seq -w 002 015); do sha256sum -c "evidence/B${n}_MANIFEST.sha256"; done; sha256sum -c evidence/B015B_MANIFEST.sha256; sha256sum -c evidence/B015C_MANIFEST.sha256; sha256sum -c evidence/B015D_MANIFEST.sha256; }
check
D=$(mktemp -d); trap 'rm -rf "$D"' EXIT
cp -a engine backends "$D/"
export RUSTFLAGS=-Dunsafe-code CARGO_TARGET_DIR="$D/target"
for mode in debug release; do
 args=(); [[ $mode != release ]] || args+=(--release)
 cargo run --locked --offline "${args[@]}" --manifest-path "$D/backends/cpu/Cargo.toml" --example b015d | tee "$D/$mode.log"
 grep -qx 'B015D_CASES: 10000 PASS' "$D/$mode.log"
done
cmp "$D/debug.log" "$D/release.log"
check
echo 'B015D_REUSE: PASS'
