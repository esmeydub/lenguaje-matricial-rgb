#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")/.."
export LC_ALL=C
bash tests/verify.sh
device=${1:-software}
python3 -B tests/gpu_reduction_contracts.py "$device"
backends/gpu/reduction/mrg verify examples/mrg_gpu/reducir_suma.mrg --device "$device"
bash tests/verify.sh
echo 'GPU_REDUCTION: PASS'
