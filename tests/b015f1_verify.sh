#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
check(){ sha256sum -c MANIFEST.sha256; for n in $(seq -w 002 015); do sha256sum -c "evidence/B${n}_MANIFEST.sha256"; done; sha256sum -c evidence/B015B_MANIFEST.sha256; sha256sum -c evidence/B015C_MANIFEST.sha256; sha256sum -c evidence/B015D_MANIFEST.sha256; sha256sum -c evidence/B015E_MANIFEST.sha256; sha256sum -c evidence/B015E2_MANIFEST.sha256; sha256sum -c evidence/B015E3_MANIFEST.sha256; sha256sum -c evidence/B015F1_MANIFEST.sha256; }
check
D=$(mktemp -d); trap 'rm -rf "$D"' EXIT
cp -a engine backends "$D/"
export RUSTFLAGS=-Dunsafe-code CARGO_TARGET_DIR="$D/target"
for mode in debug release; do
 args=(); [[ $mode != release ]] || args+=(--release)
 cargo run --locked --offline "${args[@]}" --manifest-path "$D/backends/cpu/Cargo.toml" --example b015f1 -- "$D" | tee "$D/$mode.log"
 grep -qx "B015F1_DEAD_INVALID: PASS" "$D/$mode.log"
 for label in VALID OVERFLOW REFERENCE MALFORMED; do n=1000; [[ $label != VALID ]] || n=10000; grep -qx "B015F1_${label}: $n PASS" "$D/$mode.log"; done
done
diff <(grep -E "^B015F1_(DIGEST|TOTAL_ELF_BYTES):" "$D/debug.log") <(grep -E "^B015F1_(DIGEST|TOTAL_ELF_BYTES):" "$D/release.log")
check
echo 'B015F1_DCE: PASS'
