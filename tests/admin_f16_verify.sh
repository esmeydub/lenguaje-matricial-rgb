#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")/.."
bash tests/verify.sh
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
python3 -B examples/mrg_admin/generar.py "$work/sistema.mrg"
cmp "$work/sistema.mrg" examples/mrg_admin/sistema.mrg
if [[ ${1:-} == --headless ]]; then
    python3 -B tests/admin_f16_contracts.py --headless
else
    GDK_BACKEND=x11 xvfb-run -a /usr/bin/python3 -B tests/admin_f16_contracts.py "$@"
fi
bash tests/verify.sh
echo 'MRG_F16: PASS'
