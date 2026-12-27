# Fase 16 — Sistema administrativo MRG

**PASS local.** [sistema.mrg](../examples/mrg_admin/sistema.mrg) abre la ventana de fase 15 con una pestaña administrativa. Permite registrar un pedido con total MRG, ver y filtrar la tabla, avanzar de Pendiente a Confirmado y Completado o cancelar antes de completar. Registra cada movimiento y conserva los pedidos al reabrir la base SQLite. El resumen informa el conteo por estado y el total completado.

| Verificación | Resultado |
|---|---|
| Referencia independiente | 32 pedidos con totales, estados, generaciones, filtros y resumen equivalentes. |
| Persistencia y autoridad de transición | Reapertura, rechazo de base ajena, rollback al fallar un movimiento y un solo éxito entre dos escritores competidores. |
| Validación local | Campos y rangos inválidos, texto con caracteres de SQL como dato, checksum alterado y destinos terminales rechazados. |
| Ventana GTK | Registro de cuatro pedidos, envío con Enter, tres cambios de estado, filtro, nombres accesibles de controles y reapertura. |

La suite de ventana se ejecutó con GTK 3.24 y Xvfb. La [captura](../examples/mrg_admin/pedidos.png) muestra datos generados por la prueba. El alcance de seguridad y accesibilidad corresponde a estas comprobaciones locales. La aplicación no incorpora autenticación remota.

## Rendimiento y tamaño

La [campaña local](ADMIN_F16_MEDICIONES.json) usó 1.000 pedidos en un archivo SQLite temporal, con 1.000 transiciones, 100 consultas filtradas y 100 resúmenes. Registra el tiempo de la operación completa en el servicio o almacén, fuera de la interfaz gráfica.

| Operación | p50 | p95 | p99 |
|---|---:|---:|---:|
| Alta | 9,619 ms | 14,012 ms | 15,848 ms |
| Transición | 9,572 ms | 13,557 ms | 15,540 ms |
| Filtro de 50 filas | 0,132 ms | 0,175 ms | 0,223 ms |
| Resumen | 0,251 ms | 0,305 ms | 0,346 ms |

El archivo MRG ocupa 2.212 bytes y la base de 1.000 pedidos ocupó 200.704 bytes. Estos tamaños excluyen el ejecutor Python y las bibliotecas del sistema.

Pasaron las regresiones de fase 14 y fase 15. Se verificaron los hashes de los 633 archivos preexistentes. [Manifiesto](ADMIN_F16_MANIFEST.sha256).

```bash
bash tests/admin_f16_verify.sh
bash tests/admin_f16_verify.sh --headless
python3 -B benchmarks/admin_f16/measure.py
```
