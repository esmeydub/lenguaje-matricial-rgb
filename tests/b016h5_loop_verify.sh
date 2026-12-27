#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")/.."
export LC_ALL=C PYTHONPATH=benchmarks
[[ $(uname -sm) == "Linux x86_64" ]]
bash tests/verify.sh
python3 -B -m h5_loop.run "$@"
bash tests/verify.sh
echo 'B016H5_LOOP: PASS'
