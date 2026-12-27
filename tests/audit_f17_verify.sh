#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")/.."
export LC_ALL=C
bash tests/verify.sh
python3 -B benchmarks/f17/fuzz.py "$@"
python3 -B benchmarks/f17/invariants.py
bash tests/component_collaboration_f14_verify.sh
bash tests/admin_f16_verify.sh --headless
bash tests/verify.sh
echo 'MRG_F17: PASS'
