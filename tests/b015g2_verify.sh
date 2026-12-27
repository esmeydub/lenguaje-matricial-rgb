#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
check(){ sha256sum -c MANIFEST.sha256; for n in $(seq -w 002 015); do sha256sum -c "evidence/B${n}_MANIFEST.sha256"; done; sha256sum -c evidence/B015B_MANIFEST.sha256; sha256sum -c evidence/B015C_MANIFEST.sha256; sha256sum -c evidence/B015D_MANIFEST.sha256; sha256sum -c evidence/B015E_MANIFEST.sha256; sha256sum -c evidence/B015E2_MANIFEST.sha256; sha256sum -c evidence/B015E3_MANIFEST.sha256; sha256sum -c evidence/B015F1_MANIFEST.sha256; sha256sum -c evidence/B015F2_MANIFEST.sha256; sha256sum -c evidence/B015F2R_MANIFEST.sha256; sha256sum -c evidence/B015F3_MANIFEST.sha256; sha256sum -c evidence/B015G_MANIFEST.sha256; sha256sum -c evidence/B015G2_MANIFEST.sha256; }
check
D=$(mktemp -d); trap 'rm -rf "$D"' EXIT
cp -a engine backends "$D/"
export RUSTFLAGS=-Dunsafe-code CARGO_TARGET_DIR="$D/target"
cargo run --locked --offline --release --manifest-path "$D/backends/cpu/Cargo.toml" --example b015g2 -- "$D"
python3 benchmarks/b015g2.py "$D"
check
echo 'B015G2: PASS'
