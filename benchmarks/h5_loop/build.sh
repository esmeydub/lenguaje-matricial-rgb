#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")/../.."
if [[ $# != 2 ]]; then
    echo 'Uso desde la raíz: bash benchmarks/h5_loop/build.sh FUENTE.mrg DESTINO.elf' >&2
    exit 2
fi
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
cp -a -- engine backends "$work/"
export CARGO_TARGET_DIR="$work/target" RUSTFLAGS=-Dunsafe-code
cargo build --offline --locked --quiet --release --manifest-path "$work/backends/cpu/Cargo.toml" \
    --example b016h4e --example b016h5_loop
"$CARGO_TARGET_DIR/release/examples/b016h4e" compile "$1" "$work/baseline.elf"
"$CARGO_TARGET_DIR/release/examples/b016h5_loop" compile "$1" "$work/optimized.elf"
PYTHONPATH=benchmarks python3 -B -m h5_loop.audit "$1" "$work/baseline.elf" "$work/optimized.elf" "$2"
