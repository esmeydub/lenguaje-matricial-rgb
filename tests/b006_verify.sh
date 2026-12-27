#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
sha256sum -c evidence/B006_MANIFEST.sha256
bash tests/b005_verify.sh
D=$(mktemp -d)
trap 'rm -rf "$D"' EXIT
cp -a engine/grammar "$D/grammar"
mkdir -p "$D/grammar/examples"
cp benchmarks/b006.rs "$D/grammar/examples/b006.rs"
export CARGO_TARGET_DIR="$D/target" RUSTFLAGS=-Dunsafe-code
for run in 1 2 3; do
 echo "=== B006 RUN $run ==="
 cargo run --locked --offline --release --manifest-path "$D/grammar/Cargo.toml" --example b006
done
sha256sum -c evidence/B005_MANIFEST.sha256
sha256sum -c evidence/B006_MANIFEST.sha256
echo 'B006_MEASUREMENT: PASS'
