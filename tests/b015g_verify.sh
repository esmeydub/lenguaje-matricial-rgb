#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
check(){ sha256sum -c MANIFEST.sha256; for n in $(seq -w 002 015); do sha256sum -c "evidence/B${n}_MANIFEST.sha256"; done; sha256sum -c evidence/B015B_MANIFEST.sha256; sha256sum -c evidence/B015C_MANIFEST.sha256; sha256sum -c evidence/B015D_MANIFEST.sha256; sha256sum -c evidence/B015E_MANIFEST.sha256; sha256sum -c evidence/B015E2_MANIFEST.sha256; sha256sum -c evidence/B015E3_MANIFEST.sha256; sha256sum -c evidence/B015F1_MANIFEST.sha256; sha256sum -c evidence/B015F2_MANIFEST.sha256; sha256sum -c evidence/B015F2R_MANIFEST.sha256; sha256sum -c evidence/B015F3_MANIFEST.sha256; sha256sum -c evidence/B015G_MANIFEST.sha256; }
check
D=$(mktemp -d); trap 'rm -rf "$D"' EXIT
cp -a engine backends "$D/"
export RUSTFLAGS=-Dunsafe-code CARGO_TARGET_DIR="$D/target"
for mode in debug release; do
 args=(); [[ $mode != release ]] || args+=(--release)
 cargo run --locked --offline "${args[@]}" --manifest-path "$D/backends/cpu/Cargo.toml" --example b015g -- "$D" | tee "$D/$mode.log"
 grep -qx 'B015G_CASES: 65000 PASS' "$D/$mode.log"
done
diff <(grep '^B015G_ARTIFACT ' "$D/debug.log") <(grep '^B015G_ARTIFACT ' "$D/release.log")
check
echo 'B015G_CONSOLIDATION: PASS'
