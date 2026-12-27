#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")/.."
export LC_ALL=C PYTHONPATH=benchmarks
[[ $(uname -sm) == "Linux x86_64" ]]
snapshot=$(mktemp)
trap 'rm -f -- "$snapshot"' EXIT

bash tests/verify.sh
sha256sum MANIFEST.sha256 evidence/*_MANIFEST.sha256 > "$snapshot"
python3 -B -m h5.run "$@"
sha256sum --check --strict --quiet "$snapshot"
bash tests/verify.sh
echo 'B016H5: PASS'
