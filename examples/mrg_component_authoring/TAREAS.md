# Tareas de autoría

Todas parten del [mismo catálogo F12](../mrg_components/cotizador.json). El alias existente `importe(x)` cotiza una entrada sumando el recargo del módulo de tarifas. Se conserva la semántica U24 con overflow comprobado.

| Tarea | Objetivo |
|---|---|
| Extra | Crear `pedidos/total_extra`. Cotizar por separado ambos importes, sumar sus resultados y agregar el extra al final. |
| Límite | Crear `pedidos/bajo_tope`. Cotizar por separado ambos importes y devolver si su suma es estrictamente menor que el tope. |
| Detalle | Crear `pedidos/detalle`. Cotizar una vez y devolver el importe cotizado y si quedó por debajo del tope. |
| Actualizar | Editar `pedidos/total`. Mantener la cotización de los dos importes y añadir 5 al total. Mantener los permisos, el presupuesto y los demás componentes. |

El archivo `task.json` describe el ámbito fijado por el anfitrión. Los archivos de propuesta se conservaron tal como los escribió Codex para esta comparación.
