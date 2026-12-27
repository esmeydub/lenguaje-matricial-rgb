# Fase 14 — Dos autores y fusión verificada

**PASS local.** Dos agentes Codex escribieron propuestas F13 sobre el mismo catálogo base. El anfitrión asignó `tarifas/cotizar` a `ia_tarifas` y `pedidos/total` a `ia_pedidos`. El integrador publicó ambas como una sola versión. El [recibo](COMPONENTES_F14_FUSION.json) identifica a los autores, regiones, generaciones y SHA-256.

| Estado del catálogo | Cotización con entradas 100 y 200 |
|---|---:|
| Base | 314 |
| Solo propuesta de tarifas | 328 |
| Solo propuesta de pedidos | 325 |
| Fusión | 339 |

La publicación verificó 130 casos, incluidas entradas dinámicas, overflow, la traza de lectura del recurso y la operación ajena al lote. Invertir el orden de las propuestas produjo el mismo catálogo y la misma lista de cambios. Una instantánea previa siguió devolviendo 314. Reenlazar el segundo cambio sobre la versión nueva produjo el mismo contenido fusionado.

Se rechazaron publicación sin permiso, escritura fuera de la región, intento de declarar autoridad en el cuerpo, token de región obsoleto, dependencia omitida u obsoleta, recurso no autorizado y dos propuestas sobre la misma región. Se rechazó una propuesta con un importe incorrecto aunque compilaba. Se comprobó un caso en el que ambas propuestas cabían por separado en el presupuesto 10 y la combinación lo excedía. El catálogo se conservó en cada rechazo. Dos publicaciones competidoras produjeron un éxito y un rechazo por versión anterior.

Pasaron las regresiones M03, M05, fase 12 y fase 13. Se comprobaron los hashes de los 603 archivos preexistentes. El [manifiesto](COMPONENTES_F14_MANIFEST.sha256) enumera solo los archivos incorporados en fase 14.

```bash
bash tests/component_collaboration_f14_verify.sh
```
