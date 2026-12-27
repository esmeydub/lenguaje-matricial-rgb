#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")/.."
export LC_ALL=C
bash tests/verify.sh
python3 -B tests/sdk_f18_contracts.py "$@"
if [[ $# == 0 ]]; then
    python3 -B examples/mrg_sdk/primeros_pasos.py
fi
bash tests/verify.sh
echo 'MRG_F18: PASS'
