#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")/.."
bash tests/verify.sh
python3 -B tests/component_collaboration_f14.py
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
python3 -B engine/component_collaboration/demo.py --catalog "$work/merged.json" --record "$work/receipt.json"
cmp "$work/merged.json" examples/mrg_component_collaboration/fusionado.json
cmp "$work/receipt.json" evidence/COMPONENTES_F14_FUSION.json
bash tests/verify.sh
