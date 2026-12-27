#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
bash tests/verify.sh
bash tests/b002_verify.sh
for N in 003 004 005 006 007 008 009; do sha256sum -c "evidence/B${N}_MANIFEST.sha256"; done
D=$(mktemp -d); trap 'rm -rf "$D"' EXIT
cp -a engine/types "$D/types"
export CARGO_TARGET_DIR="$D/target" RUSTFLAGS=-Dunsafe-code
cargo test --locked --offline --manifest-path "$D/types/Cargo.toml"
cargo test --locked --offline --release --manifest-path "$D/types/Cargo.toml"
for N in 003 004 005 006 007 008 009; do sha256sum -c "evidence/B${N}_MANIFEST.sha256"; done
echo 'B009_TYPES_OWNERSHIP: PASS'
