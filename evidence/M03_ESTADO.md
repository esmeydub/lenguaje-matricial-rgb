# M03 — Transformación localizada

**Base.** Contratos M02 v1 y catálogo con IDs simbólicos.  
**Estado.** PASS local para el perfil de edición de una región en memoria.

Ejecutar bash tests/m03_verify.sh desde la raíz. Se comprobaron 24 propuestas rechazadas por ambas rutas y por la publicación, con la misma instantánea tras cada rechazo. Se comparó una secuencia determinista de 60 ediciones con semilla 3016. En una prueba con dos escritores sobre la misma versión se publicó una edición y la otra fue rechazada por obsolescencia.

## Experimento reproducible

El corpus contiene una definición compartida, un dato ajeno al grafo y, por cada instancia, una definición que llama a la compartida y una fachada que llama a la instancia. Se comparan dos ediciones sobre cada catálogo, un literal de la función compartida y uno de la primera instancia. Ambas sustituyen un byte del registro lógico anterior por uno del nuevo en la representación JSON de instrumentación. Se observan los resultados, errores, contador y lecturas de las 1168 aplicaciones de entrada comparadas. Las 90 comparaciones temporizadas alternan el orden de ambas rutas y verifican igualdad de sus instantáneas. Cada combinación usa 15 muestras. El cronómetro incluye admisión, validación y construcción de la instantánea candidata. No incluye la ejecución de las entradas ni la contención del bloqueo de publicación.

| Instancias | Edición | Regiones incremental / completa | p50 incremental / completa (ms) | p95 incremental / completa (ms) |
|---:|---|---:|---:|---:|
| 8 | Compartida | 17 / 18 | 0.183 / 0.270 | 0.516 / 0.306 |
| 8 | Aislada | 2 / 18 | 0.044 / 0.272 | 0.073 / 0.372 |
| 64 | Compartida | 129 / 130 | 1.304 / 1.968 | 2.044 / 3.073 |
| 64 | Aislada | 2 / 130 | 0.086 / 1.932 | 0.199 / 3.140 |
| 512 | Compartida | 1025 / 1026 | 11.296 / 16.277 | 12.209 / 17.056 |
| 512 | Aislada | 2 / 1026 | 0.333 / 15.077 | 0.446 / 16.054 |

Medición local de una ejecución del prototipo en CPython. La latencia varía con el equipo y la carga. La edición aislada redujo el número de regiones revisadas en los tres tamaños. La edición compartida revalidó casi todo el catálogo. Para ocho instancias, el p95 de la ruta incremental compartida superó al control completo en esta corrida.

**Trazabilidad.** M03 comprueba una transformación sobre IDs estables conservando las garantías del contrato regional. La evidencia cubre solo edición individual en memoria. El manifiesto enumera los archivos de este bloque para verificarlos o retirarlos selectivamente. La continuidad de la línea matricial corresponde a M04.
