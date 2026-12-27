#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
check(){ sha256sum -c MANIFEST.sha256; for n in 002 003 004 005 006 007 008 009 010 011; do sha256sum -c "evidence/B${n}_MANIFEST.sha256"; done; }
check
D=$(mktemp -d); trap 'rm -rf "$D"' EXIT
cp -a engine "$D/engine"
export RUSTFLAGS=-Dunsafe-code CARGO_TARGET_DIR="$D/target"
cargo test --locked --offline --manifest-path "$D/engine/integration/Cargo.toml"
cargo test --locked --offline --release --manifest-path "$D/engine/integration/Cargo.toml"
check
echo 'B011_INTEGRATION: PASS'
