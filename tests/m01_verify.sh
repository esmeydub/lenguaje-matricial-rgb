#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")/.."

check() {
    local manifest
    for manifest in MANIFEST.sha256 evidence/*_MANIFEST.sha256; do
        sha256sum --check --strict --quiet "$manifest"
    done
}

check
python3 -B benchmarks/m01_spatial.py --samples 31
check
echo 'M01_SPATIAL: PASS'
