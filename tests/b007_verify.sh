#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
check(){ sha256sum -c MANIFEST.sha256; for n in 002 003 004 005 006 007; do sha256sum -c "evidence/B${n}_MANIFEST.sha256"; done; }
check
D=$(mktemp -d)
trap 'rm -rf "$D"' EXIT
cp -a engine/grammar engine/regional "$D/"
export CARGO_TARGET_DIR="$D/target" RUSTFLAGS=-Dunsafe-code
cargo test --locked --offline --manifest-path "$D/regional/Cargo.toml"
cargo test --locked --offline --release --manifest-path "$D/regional/Cargo.toml"
for i in 1 2 3; do echo "=== B007 RUN $i ==="; cargo run --locked --offline --release --manifest-path "$D/regional/Cargo.toml" --example b007; done
check
echo 'B007_REGIONAL: PASS'
