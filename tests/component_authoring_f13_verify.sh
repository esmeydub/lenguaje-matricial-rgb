#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")/.."
bash tests/verify.sh
python3 -B tests/component_authoring_f13.py
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
engine/component_authoring/mrg-author build examples/mrg_component_authoring/actualizar/task.json \
    examples/mrg_components/cotizador.json --mode structured \
    < examples/mrg_component_authoring/actualizar/structured.json > "$work/catalog.json"
engine/components/mrg-components "$work/catalog.json" run pedidos/total 100 200 \
    --fuel 20 --grant invoke:pedidos/total --grant invoke:tarifas/cotizar \
    --grant invoke:tarifas/cotizar/aplicar --grant read:tarifas/cotizar/recargo > "$work/result.json"
python3 -B -c 'import json,sys; assert json.load(open(sys.argv[1]))["values"] == [319]' "$work/result.json"
bash tests/verify.sh
echo 'MRG_F13: PASS'
