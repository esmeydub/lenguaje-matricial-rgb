#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")/.."
bash tests/verify.sh
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
cp -a -- engine backends "$work/"
export RUSTFLAGS=-Dunsafe-code CARGO_TARGET_DIR="$work/target"

python3 -B examples/m05_despacho/embalaje/fuente.py emitir "$work/embalaje.mrg"
python3 -B examples/m05_despacho/tarifa/fuente.py --emitir "$work/tarifa.mrg"
for region in embalaje tarifa; do
    cmp "examples/m05_despacho/$region/programa.mrg" "$work/$region.mrg"
done

for mode in debug release; do
    flags=()
    if [[ $mode == release ]]; then flags=(--release); fi
    cargo build --offline --locked --quiet "${flags[@]}" --manifest-path "$work/backends/cpu/Cargo.toml" --example mrg_b016a
    compiler="$CARGO_TARGET_DIR/$mode/examples/mrg_b016a"
    python3 -B tests/m05_contracts.py "$compiler"
    for region in embalaje tarifa; do
        "$compiler" compile "$work/$region.mrg" -o "$work/$mode-$region.elf"
        "$compiler" verify "$work/$mode-$region.elf"
    done
done
for region in embalaje tarifa; do
    cmp "$work/debug-$region.elf" "$work/release-$region.elf"
done

PYTHONPATH=benchmarks python3 -B -m m05.dispatch --compiler "$compiler" 1000 24 125 > "$work/quote.json"
python3 - "$work/quote.json" <<'PY'
import json
import sys
with open(sys.argv[1]) as source:
    quote = json.load(source)
assert quote == dict(unidades=1000, capacidad=24, cajas=42, centavos_por_caja=125, total_centavos=5750)
print("M05_INTERFACE: PASS unidades=1000 cajas=42 total_centavos=5750")
PY
bash tests/verify.sh
echo 'M05_COLLABORATION_SYSTEM: PASS'
