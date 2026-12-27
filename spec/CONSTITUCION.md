## 3. Constitución: reglas y leyes no negociables

| ID | Ley | Consecuencia |
|---|---|---|
| L01 | Unidad mínima RGB | La representación fuente canónica se define sobre píxeles exactos. |
| L02 | Cinco expresiones | X,Y,R,G,B se interpretan estructuralmente; no se confunden con dimensiones físicas. |
| L03 | Exactitud | Prohibir pérdida, corrección gamma, interpolación o interpretación óptica del código. |
| L04 | Semántica determinista | Una misma estructura válida tiene significado definido; la aleatoriedad y entradas externas son explícitas. |
| L05 | Metal nativo | El programa final ejecuta instrucciones de la ISA objetivo; no se exige una VM. |
| L06 | Seguridad por construcción | Ninguna operación válida puede violar propiedad, límites o vida de memoria. |
| L07 | Sin unsafe | No introducir mecanismos de evasión de garantías; dependencias y fronteras externas se auditan. |
| L08 | Propiedad | Lectura compartida o escritura exclusiva; transferencia y liberación explícitamente definidas. |
| L09 | Composición | Las regiones pueden contener y referenciar otras estructuras con tipos y límites verificables. |
| L10 | IA nativa | La generación directa de estructuras es primaria; texto auxiliar es opcional. |
| L11 | Archivo único | El artefacto reúne representación, recursos y metadatos requeridos; no implica ausencia de SO/controladores. |
| L12 | Integridad y autenticidad | Hash y firma cuando corresponda; un hash solo no autentica al autor. |
| L13 | Autoridad mínima | Acceso a archivos, red, GPU y dispositivos mediante capacidades explícitas. |
| L14 | Recursos acotados | Presupuestos de memoria, profundidad, tiempo y concurrencia; fallos controlados. |
| L15 | Evidencia | Ninguna mejora se declara sin comparación reproducible y equivalente. |
| L16 | Evolución controlada | Toda modificación de semántica requiere versión, decisión documentada y pruebas de regresión. |
| L17 | Separación IA/motor | La IA propone; el motor valida y compila; la IA no puede alterar las leyes. |
| L18 | Portabilidad explícita | Diferenciar semántica portable de instrucciones específicas de cada ISA. |
| L19 | Reproducibilidad | Entradas, herramientas, parámetros, hashes y resultados se registran. |
| L20 | No complejidad gratuita | Cada canal, capa y operación debe justificar su costo y beneficio. |

Las asignaciones particulares R=operación, G=origen, B=destino son hipótesis, no leyes. No congelarlas antes de comparar alternativas. Las comprobaciones estáticas podrán eliminar comprobaciones dinámicas únicamente cuando exista una demostración válida; jamás por omisión arbitraria.

