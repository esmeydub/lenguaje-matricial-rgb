# B016-H4-C1

**Base** B016-H4B-R1. **Fecha** 25 de diciembre de 2026. **Estado** PASS local.

Ejecutar bash tests/b016h4c1_verify.sh desde la raíz. El verificador usa Cargo en copia temporal, modo locked/offline, Rust con -Dunsafe-code y GCC con advertencias fatales. Comprueba los 50 manifiestos históricos y el del candidato antes y después.

| Evidencia | Resultado por modo |
|---|---:|
| Funciones emitidas (12 entradas públicas) | 13 |
| Rechazos estáticos | 23 |
| Casos nativos | 24 201 |
| Éxitos nativos | 8 316 |
| Overflow/underflow, división por cero | 1 795 / 414 |
| Entrada inválida, presupuesto agotado | 9 792 / 3 884 |

Debug y release coinciden en ensamblador y resultados. En ambos ELF, GNU_STACK es RW y ningún segmento LOAD combina escritura y ejecución. El corpus incluye presupuesto exacto y uno menos, ciclos de 0/1/4096, rechazo de 4097, pereza y evaluación estricta, llamadas dentro de ramas y ciclos, errores, ABI y parámetros U24.

La validación se limita al perfil experimental y al corpus registrado. El ADR fija los contratos de presupuesto, pila y flujo. El bloque aporta infraestructura nativa para la integración de MRG.

**Integración reversible.** El manifiesto y su propia ruta enumeran las nueve rutas nuevas del bloque para retirarlo de forma selectiva.

**Continuidad R2.** H4-C1 supera A1 en el corpus de este bloque. El siguiente trabajo acordado es M01.
