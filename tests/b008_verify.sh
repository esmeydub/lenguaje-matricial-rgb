#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
sha256sum -c MANIFEST.sha256
for N in 002 003 004 005 006 007 008; do sha256sum -c "evidence/B${N}_MANIFEST.sha256"; done
D=$(mktemp -d); trap 'rm -rf "$D"' EXIT
cp -a engine/regions "$D/regions"
export RUSTFLAGS=-Dunsafe-code CARGO_TARGET_DIR="$D/target"
cargo test --locked --offline --manifest-path "$D/regions/Cargo.toml"
cargo test --locked --offline --release --manifest-path "$D/regions/Cargo.toml"
cmp engine/regions/Cargo.lock "$D/regions/Cargo.lock"
sha256sum -c evidence/B008_MANIFEST.sha256
echo 'B008_REGIONS: PASS'
