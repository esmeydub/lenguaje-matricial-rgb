## 11. Metodología de trabajo

Repositorio modular propuesto (nombres provisionales): `spec/`, `research/`, `engine/format/`, `engine/types/`, `engine/memory/`, `engine/graph/`, `engine/compiler/`, `backends/cpu/`, `backends/gpu/`, `ai/`, `tests/`, `benchmarks/`, `examples/`, `evidence/`, `decisions/`. No crear código ni directorios locales del usuario en esta etapa. La ruta definitiva y herramienta de construcción quedan por aprobar.

Cada bloque tendrá objetivo, dependencias, contrato, amenazas, criterios de aceptación, cambios mínimos, pruebas positivas/negativas, resultados y decisión PASS/REJECT/BLOCKED. Una fase rechazada no se convierte en base estable. Mantener versión estable anterior, cambios reversibles, registro ADR (problema, opciones, decisión, evidencia, consecuencias), manifiesto de archivos y hashes. Entregar paquetes reproducibles cuando se autorice implementación. No mezclar optimización con cambios semánticos sin aislar efectos. No repetir comprobaciones ambientales innecesarias si ya están acreditadas, pero registrar configuración usada.

### Trabajo paralelo futuro

Equipo A: especificación, formato y semántica. Equipo B: memoria, verificación y amenazas. Equipo C: hardware, backends y mediciones. Equipo D: integración, auditoría y consolidación. Contratos versionados compartidos; ningún equipo altera una interfaz sin ADR y revisión. El integrador no acepta afirmaciones sin evidencia. Si se trabaja en chats separados, mantener un MD maestro y un registro por equipo con versión base, archivos, pendientes y resultados; no asumir sincronización automática entre chats.


## 12. Validación y benchmarks

Usar referencias optimizadas equivalentes: Rust/C para CPU, CUDA o rutas GPU apropiadas para kernels, frontend de producción para UI. Medir tamaño en disco, RAM/VRAM pico, asignaciones, tiempo de compilación, inicio, latencia p50/p95/p99, throughput, energía cuando se pueda medir, transferencias y corrección. Registrar hardware, SO, drivers, compiladores, flags, afinidad, temperatura cuando proceda, calentamiento y semillas. Repetir ejecuciones y reportar dispersión; no seleccionar solo mejores resultados. Separar tiempos de generación IA, validación, compilación y ejecución.

Pruebas: unitarias, contratos, propiedades, diferenciales, fuzzing de formato, regresiones, concurrencia, fallos de recursos, determinismo, compatibilidad y pruebas de compilación fallida. Seguridad: analizar amenazas de archivos maliciosos, referencias forjadas, desbordamientos, agotamiento, carreras, permisos y cadena de suministro. Formalizar invariantes y revisar preservación de tipos y propiedad durante optimización y generación nativa. Una suite PASS no constituye prueba absoluta de ausencia de vulnerabilidades.

