#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")/.."
bash tests/verify.sh
python3 -B tests/components_f12.py
engine/components/mrg-components examples/mrg_components/cotizador.json run pedidos/total 100 200 \
    --fuel 9 --grant invoke:pedidos/total --grant invoke:tarifas/cotizar \
    --grant invoke:tarifas/cotizar/aplicar --grant read:tarifas/cotizar/recargo
bash tests/verify.sh
