#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
sha256sum -c evidence/B005_MANIFEST.sha256
bash tests/verify.sh
bash tests/b002_verify.sh
bash tests/b004_verify.sh
D=$(mktemp -d)
trap 'rm -rf "$D"' EXIT
cp -a engine/grammar "$D/grammar"
export CARGO_TARGET_DIR="$D/target" RUSTFLAGS=-Dunsafe-code
cargo test --locked --offline --manifest-path "$D/grammar/Cargo.toml" -- --nocapture
cargo test --locked --offline --release --manifest-path "$D/grammar/Cargo.toml" -- --nocapture
sha256sum -c evidence/B005_MANIFEST.sha256
sha256sum -c evidence/B003_MANIFEST.sha256
sha256sum -c evidence/B004_MANIFEST.sha256
echo 'B005_GRAMMAR: PASS'
