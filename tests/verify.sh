#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")/.."

manifests=(MANIFEST.sha256 evidence/*_MANIFEST.sha256)
for manifest in "${manifests[@]}"; do
    sha256sum --check --strict --quiet "$manifest"
done
for law in $(seq -w 1 20); do
    grep -qF "| L$law |" spec/CONSTITUCION.md
done
printf 'MRG_INTEGRIDAD: PASS manifiestos=%s\n' "${#manifests[@]}"
