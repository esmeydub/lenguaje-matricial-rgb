# Colaboración de dos IA sobre un cotizador

Dos agentes de Codex escribieron propuestas independientes para el mismo catálogo base.

| Autor local | Región autorizada | Cambio |
|---|---|---|
| `ia_tarifas` | `tarifas/cotizar` | Lee el recurso una vez y aplica el doble del recargo. |
| `ia_pedidos` | `pedidos/total` | Mantiene las dos llamadas a tarifas y suma un cargo de manejo de 11. |

La cotización con entradas 100 y 200 da 314 en el catálogo base, 328 con tarifas solamente, 325 con pedidos solamente y 339 con la fusión. Las propuestas permanecen en sus carpetas y el [catálogo fusionado](fusionado.json) usa el formato F12.

```bash
bash tests/component_collaboration_f14_verify.sh
python3 -B engine/component_collaboration/demo.py --catalog /tmp/f14-catalog.json --record /tmp/f14-receipt.json
engine/components/mrg-components examples/mrg_component_collaboration/fusionado.json run pedidos/total 100 200 \
  --fuel 20 --grant invoke:pedidos/total --grant invoke:tarifas/cotizar --grant read:tarifas/recargo
```
