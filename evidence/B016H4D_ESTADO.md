# B016-H4-D — Vida útil y reutilización física

**Base.** B016-H4-C2. **Estado.** PASS local para el perfil experimental Linux x86-64 SysV.

**Hipótesis.** Regiones que no coexisten pueden reutilizar almacenamiento y conservar los mismos resultados, errores, presupuesto de ejecución y garantías de limpieza que el control de asignación fija.

## Asignación observada

| Caso del corpus | Pool local fijo → reutilizado | Pico de pila fijo → reutilizado |
|---|---:|---:|
| Nueva región tras una llamada que consume al dueño | 32 → 16 bytes | 144 → 128 bytes |
| Dos regiones consecutivas de 255 celdas | 2 040 → 1 020 bytes | 2 112 → 1 104 bytes |
| Ramas excluyentes con una región del padre viva | 768 → 512 bytes | 896 → 640 bytes |
| Cuerpo de ciclo y región creada después del ciclo | 896 → 512 bytes | 992 → 608 bytes |
| Dos regiones vivas durante una llamada con préstamo | 32 → 32 bytes | 160 → 160 bytes |
| Regiones vivas en marcos de llamador y callee | 80 → 80 bytes locales | 304 → 304 bytes |

En el último caso, los dos marcos contabilizan 176 bytes agregados para regiones. El corpus prueba el presupuesto justo y el rechazo por un byte debajo, tanto en memoria como en pila. En el caso secuencial, el límite de 1 020 bytes de memoria admite la asignación reutilizada y rechaza el control fijo. Estas cifras son reservas del plan, con cuatro bytes físicos por celda.

## Verificación

Ejecutar bash tests/b016h4d_verify.sh desde la raíz. El verificador comprueba el árbol y ejecuta Cargo en una copia temporal con modo offline, locked y -Dunsafe-code. Prueba GCC con avisos fatales y lee los segmentos ELF de ambos layouts.

- Tres pruebas del certificado, incluida la detección de un solapamiento de un solo slot y de un intervalo que excede el pool.
- 34 rechazos estáticos conservados de C2.
- Por modo y por asignación, 16 875 casos específicos de H4-D más 20 328 casos nativos del corpus C2. Los oráculos C comprueban resultados y estados en ramas, ciclos, llamadas, índices fuera de rango, desbordamientos y agotamiento. También se ejecutan las 13 sondas de limpieza de C2.
- Coincidencia de resultados entre asignaciones fija y reutilizada. Cada asignación produce el mismo ensamblador en debug y release.
- Pila ELF RW y segmentos LOAD con separación de escritura y ejecución en ambos layouts.

**Trazabilidad.** H4-D reduce la reserva física que requerirán las regiones MRG cuando se integren en la ruta de compilación. La autoridad y la vida útil se validan antes de asignar direcciones. El siguiente bloque de integración es H4-E. El manifiesto enumera los archivos nuevos para volver a verificarlos o retirarlos selectivamente.
