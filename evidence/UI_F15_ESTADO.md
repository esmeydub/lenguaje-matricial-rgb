# Fase 15 — Frontend demostrador MRG

**PASS local.** El [cotizador](../examples/mrg_ui/cotizador.mrg) abre una ventana GTK con Inicio, Cotizar e Historial. El archivo de aplicación ocupa 1.297 bytes y contiene escenas RGB, textos y el catálogo F14. Ese tamaño excluye el ejecutor y sus dependencias.

| Prueba | Resultado |
|---|---|
| Archivo único | Regeneración byte por byte y rechazo de cuatro archivos dañados. |
| Estado | Resultado 339 para las entradas 100 y 200, seis entradas inválidas rechazadas y retención de hasta 1.000 filas. |
| Ventana GTK | Navegación entre tres pantallas, envío con Enter, rechazo visible de entrada inválida, cinco filas y cinco barras. |
| Integración | La lógica de cálculo se ejecuta mediante el componente fusionado de fase 14. |

Se verificó la ventana GTK 3.24 en pantalla virtual X11 con Xvfb. La [captura](../examples/mrg_ui/historial.png) muestra la tabla y la gráfica que produjo la prueba. La ventana usa widgets nativos y el cálculo usa el intérprete regional F12. El historial dura la sesión.

Pasaron las regresiones de fases 12, 13 y 14, y del CPU canónico. El manifiesto registra solo los archivos nuevos. Se verificaron los hashes de los 619 archivos preexistentes.

```bash
bash tests/ui_f15_verify.sh
bash tests/ui_f15_verify.sh --headless
```
