# B016-H4-C2 — Propiedad integrada con ejecución nativa

**Base.** B016-F, H3, H1 y H4-C1.  
**Estado.** PASS local del perfil experimental C2. La puerta R2 A2 incluye además la asignación física guiada por vida de H4-D.

**Hipótesis.** Un emisor puede resolver las operaciones de memoria con propiedad verificada estáticamente, ejecutar préstamos y transferencias en el flujo nativo, y sostener los resultados y errores de un oráculo independiente con el presupuesto compartido.

| Evidencia | Resultado por modo |
|---|---:|
| Funciones emitidas | 12 |
| Rechazos estáticos | 34 |
| Casos nativos contra el oráculo C | 20 328 |
| Éxitos nativos | 5 278 |
| Desbordamiento y división por cero | 234 / 280 |
| Entrada inválida y presupuesto agotado | 4 328 / 5 282 |
| Índice fuera de límites | 4 926 |
| Sondas nativas de limpieza y conservación | 13 |

Los negativos cubren conflictos de lectores y escritores, uso después de mover o destruir, generación obsoleta, préstamo escapado, violación en joins y backedges, tipos, longitud o modo de llamada incorrectos, visibilidad y presupuestos. El corpus incluye ramas perezosas, ciclos de 0, 2 y 4096 iteraciones, creación local dentro de un ciclo, un buffer de 255 celdas, transferencia anidada y errores antes o después de un acceso.

El puente de C1 comprueba registros preservados y restauración de pila. Las sondas C2 ejercitan destinos internos desde un arnés de pruebas y observan el buffer transferido, el buffer prestado y sus dos centinelas adyacentes. Se comprobó que las transferencias se limpian en éxito, error aritmético, error de límites y agotamiento. Los préstamos conservan el contenido salvo escrituras del propio callee, incluidas las realizadas antes del agotamiento.

El ensamblador y las salidas de prueba coinciden en debug y release. Los ELF de prueba tienen GNU_STACK RW y carecen de segmentos LOAD simultáneamente escribibles y ejecutables. La verificación no sustituye la de instrucciones nativas de H4-E.

**Reproducción.** Ejecutar bash tests/b016h4c2_verify.sh. Cargo se ejecuta con locked, offline y -Dunsafe-code en copia temporal. GCC trata advertencias como errores. El oráculo y el puente se usan solo en pruebas. El manifiesto enumera los archivos nuevos y permite verificarlos o retirarlos selectivamente.

**Trazabilidad.** El bloque implementa el contrato de propiedad que las futuras regiones MRG usarán en presencia de control y llamadas nativas. C2 usa reservas fijas y una región entrante por función. La continuación de esta línea es H4-D.
