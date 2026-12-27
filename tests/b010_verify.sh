#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
check(){ sha256sum -c MANIFEST.sha256; for n in 002 003 004 005 006 007 008 009 010; do sha256sum -c "evidence/B${n}_MANIFEST.sha256"; done; }
check
D=$(mktemp -d)
trap 'rm -rf "$D"' EXIT
cp -a engine/types engine/graph "$D/"
export CARGO_TARGET_DIR="$D/target" RUSTFLAGS=-Dunsafe-code
cargo test --locked --offline --manifest-path "$D/graph/Cargo.toml"
cargo test --locked --offline --release --manifest-path "$D/graph/Cargo.toml"
check
echo 'B010_GRAPH: PASS'
