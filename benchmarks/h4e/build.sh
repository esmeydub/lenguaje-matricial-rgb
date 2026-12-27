#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")/../.."
if [[ $# != 2 ]]; then
    echo 'Uso desde la raíz: bash benchmarks/h4e/build.sh FUENTE.mrg DESTINO.elf' >&2
    exit 2
fi
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
cp -a -- engine backends "$work/"
export CARGO_TARGET_DIR="$work/target" RUSTFLAGS=-Dunsafe-code
cargo build --offline --locked --quiet --release --manifest-path "$work/backends/cpu/Cargo.toml" --example b016h4e
"$CARGO_TARGET_DIR/release/examples/b016h4e" compile "$1" "$work/candidate.elf"
PYTHONPATH=benchmarks python3 -B -m h4e.verify "$1" "$work/candidate.elf" --compare --publish "$2"
