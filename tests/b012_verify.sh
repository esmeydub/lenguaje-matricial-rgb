#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
check(){ sha256sum -c MANIFEST.sha256; for n in 002 003 004 005 006 007 008 009 010 011 012; do sha256sum -c "evidence/B${n}_MANIFEST.sha256"; done; }
check
D=$(mktemp -d); trap 'rm -rf "$D"' EXIT
cp -a engine backends "$D/"
export RUSTFLAGS=-Dunsafe-code CARGO_TARGET_DIR="$D/target"
M="$D/backends/cpu/Cargo.toml"
cargo test --locked --offline --manifest-path "$M"
cargo test --locked --offline --release --manifest-path "$M"
cargo run --locked --offline --release --manifest-path "$M" --example b012 -- "$D/native.bin"
test "$(wc -c < "$D/native.bin")" -eq 101
objdump -D -b binary -m i386:x86-64 -M intel "$D/native.bin"
check
echo 'B012_EMISSION: PASS'
