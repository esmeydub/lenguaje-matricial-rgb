#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")/.."
bash tests/verify.sh
python3 -B tests/nvidia_reduction_auto.py "$@"
bash tests/verify.sh
