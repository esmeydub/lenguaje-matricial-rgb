#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
sha256sum -c evidence/B003_MANIFEST.sha256
export RUSTFLAGS='-Dunsafe-code'
export CARGO_TARGET_DIR="$(mktemp -d)"
trap 'rm -rf "$CARGO_TARGET_DIR"' EXIT
cargo test --offline --manifest-path engine/matrix/Cargo.toml
cargo test --offline --release --manifest-path engine/matrix/Cargo.toml
echo 'B003_RGB888: PASS'
