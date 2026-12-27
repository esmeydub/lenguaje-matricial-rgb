#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")/.."
export LC_ALL=C
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
stage="$work/source"
mkdir -p -- "$stage/evidence" "$stage/tests"
cp -a -- backends benchmarks engine examples sdk release "$stage/"
cp -- evidence/GPU_{VECTOR,REDUCTION,MATMUL}_{DISCRETE,INTEGRATED}.json "$stage/evidence/"
cp -- tests/sdk_f18_contracts.py "$stage/tests/"
cd -- "$work"
python3 -B "$stage/tests/sdk_f18_contracts.py"
python3 -B "$stage/examples/mrg_sdk/primeros_pasos.py"
echo 'MRG_F18_CLEAN: PASS'
