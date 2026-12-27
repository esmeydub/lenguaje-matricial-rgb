#!/usr/bin/env bash
set -euo pipefail
P="$(cd "$(dirname "$0")/.." && pwd)"
cd "$P"
sha256sum -c evidence/B004_MANIFEST.sha256
sha256sum -c evidence/B003_MANIFEST.sha256
D=$(mktemp -d); trap 'rm -rf "$D"' EXIT
cp -a engine "$D/engine"
export CARGO_TARGET_DIR="$D/target" RUSTFLAGS=-Dunsafe-code
cargo test --offline --manifest-path "$D/engine/matrix/Cargo.toml"
cargo test --offline --release --manifest-path "$D/engine/matrix/Cargo.toml"
cargo test --locked --offline --manifest-path "$D/engine/format/Cargo.toml"
cargo test --locked --offline --release --manifest-path "$D/engine/format/Cargo.toml"
cmp engine/format/Cargo.lock "$D/engine/format/Cargo.lock"
sha256sum -c evidence/B003_MANIFEST.sha256
sha256sum -c evidence/B004_MANIFEST.sha256
echo B004_CODEC: PASS
