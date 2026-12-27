#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")/.."
sha256sum -c evidence/B002_MANIFEST.sha256
bash -n tests/b002_probe.sh
printf '%s\n' 'B002_DOCUMENTAL: PASS' 'BACKENDS: NO IMPLEMENTADOS' 'FASE_01: ABIERTA'
