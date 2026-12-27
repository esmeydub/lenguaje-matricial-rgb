#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")/.."

bash tests/verify.sh
python3 -B tests/m04_contracts.py
bash tests/verify.sh
echo 'M04_CONSTRUCTOR: PASS'
echo 'M04_CONTROL_SOLICITUDES: PASS'
echo 'M04_INFERENCIA_REAL: BLOCKED sin modelo local disponible'
