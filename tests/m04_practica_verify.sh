#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")/.."
bash tests/verify.sh

work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
cp -a -- engine backends "$work/"
export RUSTFLAGS=-Dunsafe-code CARGO_TARGET_DIR="$work/target"

for mode in debug release; do
    flags=()
    if [[ $mode == release ]]; then flags=(--release); fi
    cargo build --quiet --offline --locked "${flags[@]}" \
        --manifest-path "$work/backends/cpu/Cargo.toml" --example mrg_b016a
    cli="$CARGO_TARGET_DIR/$mode/examples/mrg_b016a"
    artifacts=()
    for name in 01_base 02_reserva_con_fallo 03_despacho; do
        src="examples/m04_despacho/$name.mrg"
        out="$work/$mode-$name.elf"
        "$cli" check "$src"
        "$cli" compile "$src" -o "$out"
        "$cli" verify "$out"
        artifacts+=("$out")
    done
    python3 -B tests/m04_practica_contracts.py "${artifacts[@]}"
done

for name in 01_base 02_reserva_con_fallo 03_despacho; do
    cmp "$work/debug-$name.elf" "$work/release-$name.elf"
done
bash tests/verify.sh
echo 'M04_PRACTICA: PASS'
