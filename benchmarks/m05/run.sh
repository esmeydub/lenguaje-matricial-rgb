#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")/../.."
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
cp -a -- engine backends "$work/"
export RUSTFLAGS=-Dunsafe-code CARGO_TARGET_DIR="$work/target"
cargo build --offline --locked --quiet --release --manifest-path "$work/backends/cpu/Cargo.toml" --example mrg_b016a
PYTHONPATH=benchmarks python3 -B -m m05.dispatch --compiler "$CARGO_TARGET_DIR/release/examples/mrg_b016a" "$@"
