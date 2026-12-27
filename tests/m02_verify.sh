#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")/.."

bash tests/verify.sh
python3 -B tests/m02_contracts.py
bash tests/verify.sh
echo 'M02_COMPOSITION: PASS'
