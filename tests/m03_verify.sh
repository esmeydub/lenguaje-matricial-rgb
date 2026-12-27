#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")/.."

bash tests/verify.sh
python3 -B tests/m03_contracts.py
bash tests/verify.sh
echo 'M03_TRANSFORMATION: PASS'
