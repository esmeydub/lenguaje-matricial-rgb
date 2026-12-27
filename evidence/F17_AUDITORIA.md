# Fase 17 — Auditoría local, fuzzing e invariantes

**PASS del corpus y de las regresiones.** La fase auditó las fronteras locales de entrada, generación nativa, permisos, publicación y persistencia. La revisión independiente fue estática y cubrió CPU, Vulkan, fusión de componentes y SQLite. El código de los bloques anteriores conservó sus hashes. El informe de [garantías y condiciones de validez](../spec/GARANTIAS_F17.md) detalla qué propiedades se observaron o modelaron.

## Fuzzing

Se probaron **11.264 entradas** con semilla 170019. Incluye 10 lectores o frontends con 1.024 entradas cada uno y 512 entradas para cada compilador Rust. Cada compilador usó 11 semillas nativas. Se incluyeron controles aprobados, recortes, cambios de bits, datos sintéticos y cambios con checksum actualizado para llegar a la validación interior. Los compiladores corrieron con límites por proceso y con directorios temporales. Los ELF de la campaña se inspeccionaron como archivos.

| Grupo | Entradas | Aceptadas | Rechazadas |
|---|---:|---:|---:|
| Lectores y frontends | 10.240 | 1.016 | 9.224 |
| Compiladores nativos | 1.024 | 64 | 960 |
| Total | 11.264 | 1.080 | 10.184 |

Hubo **cero señales, tiempos agotados o excepciones inesperadas**. La aceptación en lectores estructurales incluye controles y entradas que conservan su estructura. Esa aceptación no equivale por sí sola a autorizar ejecución. [Resultados por perfil](F17_FUZZ.json).

## Límites confirmados y prioridad de seguimiento

Las prioridades se refieren a una eventual apertura a usuarios o archivos externos. No se identificaron incidentes de explotación confirmados en el alcance auditado.

| ID | Prioridad | Evidencia y alcance |
|---|---|---|
| F17-01 | Alta para exposición externa | El verificador diferencial ejecuta candidatos generados por las herramientas de confianza con la autoridad local. El entorno vacío, cwd temporal y timeout limitan el ensayo. Falta aislamiento del proceso para considerar ELF arbitrario. [Comparación y modos](../benchmarks/h4e/verify.py) |
| F17-02 | Media | El selector estima la memoria antes de elegir GPU y verifica los bytes reales después de las reservas y antes del envío. Esa secuencia impide presentar el presupuesto como cota de pico durante las reservas. [Ejecutor heterogéneo](../backends/heterogeneous/runner.c) |
| F17-03 | Media para distribución | El anfitrión asigna autores y publica lotes en memoria. CRC32 y hashes sirven para los controles documentados de integridad. El flujo actual depende de la autoridad local para autenticar la procedencia. [Publicación F14](../engine/component_collaboration/workspace.py) |
| F17-04 | Media para uso compartido | La aplicación admite una base existente por versión e identificador. La transición y su registro son transaccionales a través de la API. El archivo SQLite y quien puede escribirlo siguen en la base de confianza del operador. [Almacén](../engine/admin_f16/store.py) |
| F17-05 | Baja | Clang marcó una comprobación redundante de EOF en la lectura de SPIR-V. Ocho avisos adicionales dependían de considerar que la función de fallo regresaba. Desaparecieron al declarar su salida de proceso en una copia temporal del análisis. Clippy emitió un aviso de estilo sobre el uso de chunks de longitud fija. [Lector SPIR-V](../backends/gpu/device.c) |

Se revisó el grafo local de Cargo del backend CPU. El lockfile enumera nueve paquetes del árbol, sin fuentes de registro declaradas. La auditoría no consultó bases de avisos ni certificó versiones del sistema operativo, Python, SQLite, GTK, LLVM, herramientas GNU o drivers. Se usó Vulkan por software en la regresión GPU de esta fase. Las campañas previas de hardware físico siguen siendo evidencia separada.

## Pruebas adversariales y formalización acotada

- **17.034 casos del ciclo de lectura invariante.** Comparación del modelo por iteración con el cobro agrupado. Se comprobaron error de límites, agotamiento y saldo observable en éxito.
- **324 pasos de administración.** Se enumeraron 81 secuencias de cuatro acciones y se comprobaron estados, generaciones, movimientos y conservación del total en SQLite.
- **Fusión y persistencia.** Se repitieron las pruebas de alcance, versiones obsoletas, conflicto, rollback y escritores competidores en las suites F14 y F16.
- **Regresiones.** Pasaron H4-C2, H4-D, H4-E, optimización del ciclo, CPU canónico, los tres perfiles GPU, selector heterogéneo, F13, F14 y las ventanas de F15 y F16.
- **Análisis estático.** Clippy con `--locked --offline` y `-Dunsafe-code` para el candidato CPU, y Clang para los ejecutores Vulkan C. La anotación experimental de Clang solo se aplicó en un directorio temporal.

## Reproducción

```bash
bash tests/audit_f17_verify.sh --count 1024 --native 512
bash tests/audit_f17_static.sh
bash tests/ui_f15_verify.sh
bash tests/admin_f16_verify.sh
bash tests/verify.sh
```

Los **651 archivos preexistentes** se comprobaron byte por byte. El [manifiesto](F17_MANIFEST.sha256) enumera los archivos nuevos.
