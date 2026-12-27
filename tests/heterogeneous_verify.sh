#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")/.."
export LC_ALL=C
bash tests/verify.sh
python3 -B tests/heterogeneous_verify.py "$@"
bash tests/verify.sh
echo 'MRG_HETEROGENEOUS: PASS'
