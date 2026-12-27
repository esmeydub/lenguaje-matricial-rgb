# MRGUI001 — Demostrador de interfaz MRG

**Fase 15 de R2.** Un archivo `.mrg` contiene las escenas RGB, los textos y el catálogo regional que calcula las cotizaciones. El ejecutor de este perfil abre componentes GTK 3 en una ventana de escritorio y delega el cálculo al runtime de componentes F12.

| Sección | Codificación |
|---|---|
| Cabecera | ASCII `MRGUI001`, ancho y alto u16 LE y tamaños de textos y catálogo u32 LE. |
| Escenas | Matriz RGB888 de 7 × 3 celdas. Cada fila describe una pantalla. |
| Textos | Lista JSON UTF-8 de hasta 256 rótulos no vacíos, en un máximo de 8 KiB. |
| Catálogo | Objeto JSON de fase 12, de hasta 1 MiB. |
| Integridad | CRC32 u32 LE de todas las secciones anteriores. |

Cada celda contiene operación, operando e índice de texto en R, G y B. Las operaciones son 1 para pantalla, 2 para título o descripción, 3 para navegación, 4 para campo de importe, 5 para evento de envío, 6 para tabla y 7 para gráfica de barras. El operando identifica el destino o tipo local. El perfil inicial comprueba una gramática cerrada para Inicio, Cotizar e Historial. El relleno consiste en tripletas cero.

El formulario admite dos enteros U24 en centavos. El evento valida los campos y ejecuta `pedidos/total` con presupuesto y permisos fijados por el anfitrión. El archivo puede definir el cuerpo del componente dentro de esos límites. Los datos del formulario y las instrucciones visuales carecen de autoridad para cambiar los permisos del ejecutor. Un rechazo o un desbordamiento produce un mensaje y conserva el historial previo. Un resultado válido agrega una fila a la tabla y actualiza las barras de los últimos cinco resultados. El historial conserva hasta 1.000 cotizaciones de la sesión.

El archivo contiene los recursos propios del demostrador. Para abrirlo se requieren el ejecutor Python, GTK 3 y el runtime regional del proyecto. El frontend usa widgets GTK nativos. La lógica de negocio se ejecuta con el intérprete regional F12. El estado del demostrador vive en memoria.
