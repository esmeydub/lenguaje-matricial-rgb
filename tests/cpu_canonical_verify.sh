#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")/.."
export LC_ALL=C PYTHONPATH=benchmarks
bash tests/verify.sh
python3 -B tests/cpu_canonical_contracts.py
bash tests/verify.sh
echo 'CPU_CANONICAL: PASS'
