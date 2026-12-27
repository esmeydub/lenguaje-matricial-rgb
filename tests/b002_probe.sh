#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")/.."
mkdir -p evidence
probe() {
  printf '\n=== %s ===\n' "$*"
  if command -v "$1" >/dev/null 2>&1; then
    if timeout 20s "$@"; then :; else printf 'ESTADO: NO DISPONIBLE O ERROR (%s)\n' "$?"; fi
  else printf 'ESTADO: HERRAMIENTA AUSENTE\n'; fi
}
{
  probe uname -smr
  probe lscpu
  probe lspci -nnk
  probe nvidia-smi --query-gpu=name,driver_version,memory.total,compute_cap --format=csv
  probe vulkaninfo --summary
  probe rocminfo
  probe rustc --version
  probe cargo --version
  probe cc --version
  probe ptxas --version
  probe clang --version
  probe llc --version
  printf '\nB002_CAPTURA: COMPLETADA (no implica soporte de backend)\n'
} 2>&1 | tee evidence/B002_HARDWARE_LOCAL.txt
