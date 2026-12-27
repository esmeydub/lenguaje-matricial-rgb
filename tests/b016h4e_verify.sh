#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")/.."
export LC_ALL=C
[[ $(uname -sm) == "Linux x86_64" ]]
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
bash tests/verify.sh
sha256sum MANIFEST.sha256 evidence/*_MANIFEST.sha256 > "$work/manifests.sha256"
cp -a -- engine backends "$work/"
export RUSTFLAGS=-Dunsafe-code CARGO_TARGET_DIR="$work/target" PYTHONPATH=benchmarks
for mode in debug release; do
    flags=()
    if [[ $mode == release ]]; then flags=(--release); fi
    timeout 60 cargo build --offline --locked "${flags[@]}" \
        --manifest-path "$work/backends/cpu/Cargo.toml" --example b016h4e
    compiler="$CARGO_TARGET_DIR/$mode/examples/b016h4e"
    cases="$work/$mode"
    mkdir -- "$cases"
    "$compiler" fixtures "$cases"
    cmp "$cases/dispatch.mrg" examples/mrg_h4e/despacho.mrg
    for source in "$cases"/*.mrg; do
        timeout 15 "$compiler" compile "$source" "${source%.mrg}.elf"
    done
    cmp "$cases/dispatch.elf" examples/mrg_h4e/despacho.elf
    timeout 30 python3 -B tests/b016h4e_contracts.py "$compiler" "$cases" | tee "$work/$mode.log"
done
for made in "$work/debug"/*; do cmp "$made" "$work/release/${made##*/}"; done
cmp "$work/debug.log" "$work/release.log"
python3 -B - <<'PY_END'
from struct import pack, unpack
import subprocess

program = "examples/mrg_h4e/despacho.elf"
normal = subprocess.run([program], input=pack("<III", 264, 24, 100), capture_output=True, timeout=3, check=True)
assert unpack("<II", normal.stdout) == (13, 0)
partial = subprocess.run([program], input=b"\x01", capture_output=True, timeout=3)
assert partial.returncode == 111 and partial.stdout == b""
print("H4E_DEMO: PASS boxes=13 partial_input=111")
PY_END
sha256sum --check --strict --quiet "$work/manifests.sha256"
bash tests/verify.sh
echo 'B016H4E: PASS'
