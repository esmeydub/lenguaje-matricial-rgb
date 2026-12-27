#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")/.."
bash tests/verify.sh
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
python3 -B examples/mrg_ui/generar.py "$work/cotizador.mrg"
cmp "$work/cotizador.mrg" examples/mrg_ui/cotizador.mrg
if [[ ${1:-} == --headless ]]; then
    python3 -B tests/ui_f15_contracts.py --headless
else
    GDK_BACKEND=x11 xvfb-run -a /usr/bin/python3 -B tests/ui_f15_contracts.py "$@"
fi
bash tests/verify.sh
echo 'MRG_F15: PASS'
