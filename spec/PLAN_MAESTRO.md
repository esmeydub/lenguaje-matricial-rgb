# Plan maestro — Lenguaje binario matricial nativo para IA

**Versión:** 0.1 — diseño fundacional, 24 de diciembre de 2026  
**Estado:** investigación y especificación; no existe todavía un compilador ni un sistema ejecutable validado.  
**Nombre:** descriptivo provisional, pendiente de decisión del fundador.

## 1. Visión, ambición y misión

Crear un lenguaje de propósito general concebido desde la información binaria y la arquitectura del hardware, cuyo medio primario de expresión sea una matriz de píxeles RGB y no el texto humano. La IA deberá poder construir, relacionar, combinar y transformar sistemas completos mediante estructuras computacionales verificables. El lenguaje deberá ser rígido en seguridad y semántica, flexible en composición y sencillo de utilizar para una IA adaptada a él.

La ambición es alcanzar una arquitectura nativa para CPU y GPU, con seguridad de memoria comparable o superior a Rust, distribución en un archivo único y capacidad de representar aplicaciones, interfaces, datos, decisiones y colaboración entre IA. La meta no es colorear código existente ni crear un lenguaje gráfico convencional. Tampoco es afirmar que el color proporciona más información por bit: la ventaja deberá proceder de la semántica, la organización y la reducción de redundancia.

### Metas verificables

- Representación matricial canónica, exacta y reproducible, sin sintaxis textual obligatoria.
- Compilación anticipada a código máquina, sin intérprete ni VM obligatorios en producción.
- Seguridad de memoria constitutiva, sin escape `unsafe` ni supervisor externo como fundamento.
- Un archivo de distribución por sistema, con recursos, módulos, referencias e integridad incorporados; declarar dependencias del sistema operativo y hardware.
- Ejecución heterogénea CPU/GPU cuando resulte ventajosa y semánticamente equivalente.
- Medir facilidad de generación por IA, corrección, costo de tokens/cómputo, tamaño, tiempo de compilación y ejecución.
- Objetivo exploratorio: reducir al menos 50% el tamaño de un frontend equivalente frente a una referencia optimizada; no es un resultado ni condición para declarar éxito de todas las demás áreas.

## 2. Fundamento matemático

La unidad mínima lógica es un píxel RGB888, representado como `P=(X,Y,R,G,B)`. X e Y son expresiones de posición, no canales almacenados necesariamente en cada píxel; R, G y B son tres valores enteros de 0 a 255. Son cinco expresiones de información, no cinco dimensiones físicas. RGB posee 2^24 = 16,777,216 estados y ocupa tres bytes. Una matriz de ancho W y alto H contiene W×H píxeles y 3×W×H bytes brutos. Las coordenadas se deducen del índice y del ancho; no aportan bits gratuitos independientes. El significado de cada canal y posición será determinado por la especificación, no por la percepción del color.

| Hoja carta digital | Píxeles | Capacidad RGB bruta |
|---|---:|---:|
| 150 dpi | 2,103,750 | 6.31125 MB |
| 300 dpi | 8,415,000 | 25.245 MB |
| 600 dpi | 33,660,000 | 100.98 MB |
| 1200 dpi | 134,640,000 | 403.92 MB |

MB decimal; 25.245 MB equivalen aproximadamente a 24.08 MiB. La hoja carta es una escala experimental, no un límite del lenguaje. DPI es metadato de impresión, no propiedad computacional. El PNG experimental previo representa capacidad, no código ejecutable. JPEG queda excluido para código por su pérdida de información. PNG puede servir como transporte de laboratorio sin pérdida, pero el formato definitivo será propio. RGB888 es el perfil inicial, no una afirmación de que todas las GPU usen físicamente ese formato; evaluar alineación y formatos de transferencia sin cambiar la semántica.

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

## 4. Modelo computacional propuesto

La matriz será una representación estructural de un programa: regiones tipadas, referencias, valores, operaciones, dependencias y permisos. Una región podrá ser un módulo, función, componente, dato o recurso. La jerarquía lógica puede ser más profunda que su representación visual mediante referencias; la profundidad real se limita por presupuestos y reglas de validación.

### 4.1 Semántica de regiones

Investigar tres alternativas: (A) registros de tamaño fijo, con RGB repartido en campos; (B) regiones tipadas donde RGB completo es un valor o referencia de 24 bits; (C) modelo híbrido con registros compactos y extensiones de longitud definida. Comparar densidad, decodificación, alineación, facilidad de generación, verificación y compilación. La posición podrá expresar pertenencia, orden local o vecindad únicamente cuando la gramática lo defina. Una referencia de 24 bits puede identificar hasta 16,777,216 valores; reservar identificadores especiales reduce ese máximo. Para sistemas mayores, estudiar referencias multipíxel y direccionamiento por región.

### 4.2 Tipos y operaciones

Definir enteros de tamaños explícitos, booleanos, flotantes con reglas de precisión, vectores, matrices, bytes, cadenas, registros, variantes, arreglos, referencias tipadas y capacidades. Definir suma, resta, multiplicación, división, comparación, selección, movimiento, carga/almacenamiento seguro, llamada, retorno, repetición, bifurcación, unión y sincronización. Especificar desbordamiento, división por cero, NaN, orden de bytes y errores. No asignar opcodes definitivos hasta aprobar la gramática.

### 4.3 Control y flujo de datos

Modelar decisiones mediante nodos de condición y aristas de resultados; dependencias mediante un grafo tipado. El paralelismo se deriva de independencia demostrada, no de colores similares. Los ciclos de control son explícitos; ciclos de dependencias inválidos se rechazan. Efectos externos y orden de operaciones observables se declaran. La composición puede reutilizar una definición con múltiples instancias sin duplicar código.

### 4.4 Memoria

Separar memoria por propósito, propietario, duración y permisos: constantes, pila, regiones dinámicas, recursos compartidos inmutables, escritura exclusiva y memoria de dispositivo. Prohibir referencias colgantes, uso tras liberación, doble liberación, lecturas sin inicializar, accesos fuera de límites y carreras de datos. Definir préstamos, transferencias, destrucción, alineación, tamaños y manejo de agotamiento. No usar direcciones físicas arbitrarias como referencias fuente. Investigar tipos lineales/afines, regiones y capacidades; elegir según pruebas y formalización.

### 4.5 Concurrencia y GPU

Distinguir memoria del host y dispositivo, transferencias, sincronización, coherencia, barreras y vida de buffers. Verificar exclusividad entre tareas, índices por hilo, divergencia y acceso a memoria compartida. El motor decide CPU/GPU mediante costo estimado y medido; una tarea pequeña puede ser más rápida en CPU. GPU no ejecuta colores: ejecuta su ISA. CUDA/PTX y Vulkan/SPIR-V pueden servir como rutas de acceso o comparación, no como semántica obligatoria. El acceso directo a ISA de GPU depende de documentación, formatos de carga y controladores disponibles.

## 5. Arquitectura del motor

Flujo propuesto: matriz fuente → decodificador canónico → validador estructural y de tipos → verificación de propiedad/efectos → representación interna de dependencias → optimizador → backend objetivo → verificación de salida → artefacto nativo. La representación interna debe preservar semántica; evitar traducción textual innecesaria. La verificación de carga del contenedor no reemplaza la seguridad de memoria.

Módulos: formato, matriz, gramática, tipos, regiones, referencias, propiedad, efectos, grafo, optimización, backends, enlace/empaquetado, capacidades del SO, herramientas de diagnóstico, interfaz de IA, pruebas y benchmarks. Separar interfaces y responsabilidades; ningún módulo debe modificar memoria de otro sin contrato. Rust seguro es candidato de implementación del motor, no dependencia semántica del lenguaje. Evaluar herramientas de generación nativa y sus bases de confianza; no afirmar que prohibir unsafe en nuestro código elimina unsafe de dependencias, kernel o drivers.

### Base de confianza

Documentar compilador, verificador, cargador, bibliotecas, sistema operativo y controladores. Auditar límites FFI; si una ruta requiere una excepción incompatible con L07, detenerla y presentar alternativas, no introducirla silenciosamente. La seguridad superior a Rust exige definir amenazas y demostrar garantías adicionales; no basta con un formato binario.

## 6. Formato único y seguridad

Diseñar un contenedor versionado con encabezado mágico, versión, perfil RGB, dimensiones, tabla de regiones, tipos, referencias, código/datos, recursos, capacidades, manifiesto de arquitectura, hashes y firma opcional/obligatoria según política. Definir orden de bytes, alineación, límites máximos, reglas de extensibilidad y representación canónica. Evitar ambigüedades y solapamientos no autorizados. El archivo fuente y el ejecutable nativo pueden ser perfiles distintos del mismo formato o artefactos separados durante construcción; decidir tras prototipo. Un archivo único de distribución no obliga a que toda la memoria viva dentro del archivo.

Validación de entrada: tamaños y multiplicaciones comprobadas, referencias dentro de región, tipos compatibles, límites de profundidad, protección contra ciclos inválidos, descompresión acotada, rechazo de secciones desconocidas críticas, verificación de firma con clave confiable. Cifrado es opcional para confidencialidad; no sustituye firma, autorización ni validación. Prohibir ejecución de matrices no verificadas. Definir actualización atómica y reversión. Nunca almacenar secretos en un frontend suponiendo que el contenedor los oculta.

## 7. IA como usuaria primaria

Una IA adaptada podrá generar nodos y regiones tipadas, seleccionar operaciones, conectar dependencias, reutilizar módulos, proponer decisiones y modificar partes localizadas. No necesita memorizar millones de colores arbitrarios: utilizará una gramática factorizada, campos tipados y restricciones. La salida de un modelo actual puede requerir un adaptador estructurado; no asumir que un modelo textual o generador de imágenes produce RGB exacto de forma fiable. Investigar generación restringida, decodificación por campos, entrenamiento especializado y retroalimentación del verificador. Las imágenes generativas no son compiladores.

### Colaboración entre IA

Definir contratos de entrada/salida, objetivos, propuestas, evidencias y capacidades. Cada agente recibe regiones autorizadas; escritura exclusiva o transacciones versionadas. Fusionar cambios mediante comparación de versiones, detectar conflictos, revalidar dependencias y publicar atómicamente. Mantener trazabilidad de autoría. Las decisiones probabilísticas se representan como propuestas o resultados de inferencia; el motor aplica reglas deterministas sobre entradas explícitas. Ninguna IA se concede permisos a sí misma ni modifica el verificador en ejecución.

### Métricas de expresión

Comparar tareas equivalentes generadas en lenguaje matricial y lenguajes de referencia: éxito funcional, número de intentos, errores de tipo/memoria, tamaño de salida, costo de generación, latencia, cambios necesarios y capacidad de composición. Medir por separado tokens de modelos textuales y unidades binarias; no equipararlos. Usar tareas no vistas y repetir con semillas/configuraciones registradas. El objetivo es mayor facilidad y densidad semántica, no mayor computabilidad por tener más símbolos.

## 8. Plan de desarrollo por fases y puertas de aceptación

| Fase | Trabajo principal | Entregable y criterio de salida |
|---|---|---|
| 00 | Constitución y alcance | Aprobar leyes, amenazas, objetivos, glosario y protocolo experimental. |
| 01 | Estudio de hardware | Documentar x86-64, AMD RDNA, NVIDIA SASS/PTX, memoria, registros, ISA, ABI y restricciones de drivers; distinguir rutas realmente disponibles. |
| 02 | Laboratorio RGB | Matrices exactas, pruebas de roundtrip, tamaños, alineación, acceso por coordenadas y comparación con bytes lineales. |
| 03 | Gramática experimental | Tres codificaciones candidatas, ejemplos mínimos, decodificación inequívoca y mediciones; elegir con ADR. |
| 04 | Formato de archivo | Especificación canónica, lector/escritor seguro, corpus válido e inválido, límites y hashes. |
| 05 | Tipos y semántica | Reglas formales de valores, operaciones, errores y efectos; vectores de prueba. |
| 06 | Propiedad y memoria | Modelo de préstamos, regiones, vida y concurrencia; pruebas negativas y argumento formal de seguridad. |
| 07 | Grafo y control | Decisiones, llamadas, bucles, dependencias, efectos y paralelismo verificable. |
| 08 | Compilador CPU mínimo | Emitir y ejecutar nativamente Hola mundo, aritmética, funciones y control; sin VM obligatoria. |
| 09 | Optimización | Medir código, latencia, caché, asignaciones; preservar semántica con pruebas diferenciales. |
| 10 | Backend GPU | Primer kernel de suma/vector y reducción; validar resultados, memoria, sincronización y transferencias. |
| 11 | Ejecución heterogénea | Selección CPU/GPU y presupuestos; demostrar punto de equilibrio con cargas diversas. |
| 12 | Sistema de componentes | Jerarquías, reutilización, recursos, módulos y referencias; pruebas de composición y actualización. |
| 13 | Interfaz IA | Generador restringido, diagnóstico estructurado y reparación; medir contra generación textual. |
| 14 | Colaboración IA | Dos agentes con contratos, regiones autorizadas, conflictos y fusión verificada. |
| 15 | Frontend demostrador | Interfaz nativa con navegación, formularios, eventos, validación y gráficos; archivo único. |
| 16 | Sistema administrativo | Funcionalidad equivalente a referencia, pruebas de seguridad, accesibilidad, rendimiento y peso. |
| 17 | Auditoría y formalización | Fuzzing, pruebas adversariales, revisión independiente, garantías documentadas y límites conocidos. |
| 18 | Versión experimental pública | Especificación estable, SDK, ejemplos, reproducibilidad y matriz de compatibilidad. |

Las fases tienen dependencias: no avanzar a ejecución general antes de definir semántica y memoria; no anunciar seguridad completa antes de auditoría. Se permite investigación paralela aislada sin congelar interfaces prematuramente. No fijar fechas sin estimación de esfuerzo y disponibilidad.

## 9. Primeros experimentos obligatorios

1. **RGB exacto:** generar matrices deterministas, guardar/leer, comparar cada byte y hash; alterar un bit y comprobar detección. Comparar PNG, binario bruto y contenedor candidato. Medir almacenamiento real y memoria decodificada.
2. **Hola mundo:** definir semántica de constante, salida y finalización; generar ejecutable x86-64 Linux, verificar bytes de salida y código de retorno. El SO sigue siendo necesario para salida de consola.
3. **Decisión:** comparar dos enteros, seleccionar resultado y verificar ambas ramas; rechazar referencias inválidas.
4. **Memoria:** crear región, prestar lectura, intentar escritura simultánea inválida, transferir propiedad y destruir. Las variantes inválidas deben rechazarse.
5. **Composición:** un componente reutilizable y cien instancias; comparar duplicación frente a referencias, incluir tabla y metadatos.
6. **GPU:** suma de vectores, reducción y multiplicación matricial; comparar resultados, tiempo de transferencia, kernel y tiempo total con referencias optimizadas.
7. **IA:** generar los mismos programas desde especificaciones funcionales; medir corrección inicial y reparación.

## 10. Frontend y alcance de sistemas

El demostrador tendrá inicio, navegación, componentes reutilizables, formularios, validación, estado, eventos, tablas y gráficas. Diferenciar frontend nativo de frontend web: los navegadores actuales no ejecutan una ISA arbitraria; para web se necesitaría un backend compatible (por ejemplo WebAssembly) o integración específica, que será un perfil distinto, no sustituto del objetivo nativo. La interfaz nativa requiere integración con ventanas, entrada, renderizado, fuentes y accesibilidad. Autenticación real requiere autoridad de servidor; no confiar en decisiones del cliente. Un frontend no incluye automáticamente backend ni base de datos.

### Hipótesis de peso

Ejemplo de conversación: sistema convencional 9.3 MB frente a candidato hipotético 3 MB, reducción 67.74%; no medición. En carta 300 dpi equivaldrían a 36.84% y 11.88% de capacidad bruta. Comparar archivos de producción optimizados, comprimidos y sin comprimir, con mismos recursos y funcionalidad. Contabilizar motor, bibliotecas, código nativo, fuentes, recursos, firmas y dependencias; informar tamaño incremental y autónomo por separado. No atribuir ahorros a RGB por sí mismo. Si el candidato pesa más, registrar resultado y corregir arquitectura o hipótesis.

## 11. Metodología de trabajo

Repositorio modular propuesto (nombres provisionales): `spec/`, `research/`, `engine/format/`, `engine/types/`, `engine/memory/`, `engine/graph/`, `engine/compiler/`, `backends/cpu/`, `backends/gpu/`, `ai/`, `tests/`, `benchmarks/`, `examples/`, `evidence/`, `decisions/`. No crear código ni directorios locales del usuario en esta etapa. La ruta definitiva y herramienta de construcción quedan por aprobar.

Cada bloque tendrá objetivo, dependencias, contrato, amenazas, criterios de aceptación, cambios mínimos, pruebas positivas/negativas, resultados y decisión PASS/REJECT/BLOCKED. Una fase rechazada no se convierte en base estable. Mantener versión estable anterior, cambios reversibles, registro ADR (problema, opciones, decisión, evidencia, consecuencias), manifiesto de archivos y hashes. Entregar paquetes reproducibles cuando se autorice implementación. No mezclar optimización con cambios semánticos sin aislar efectos. No repetir comprobaciones ambientales innecesarias si ya están acreditadas, pero registrar configuración usada.

### Trabajo paralelo futuro

Equipo A: especificación, formato y semántica. Equipo B: memoria, verificación y amenazas. Equipo C: hardware, backends y mediciones. Equipo D: integración, auditoría y consolidación. Contratos versionados compartidos; ningún equipo altera una interfaz sin ADR y revisión. El integrador no acepta afirmaciones sin evidencia. Si se trabaja en chats separados, mantener un MD maestro y un registro por equipo con versión base, archivos, pendientes y resultados; no asumir sincronización automática entre chats.

## 12. Validación y benchmarks

Usar referencias optimizadas equivalentes: Rust/C para CPU, CUDA o rutas GPU apropiadas para kernels, frontend de producción para UI. Medir tamaño en disco, RAM/VRAM pico, asignaciones, tiempo de compilación, inicio, latencia p50/p95/p99, throughput, energía cuando se pueda medir, transferencias y corrección. Registrar hardware, SO, drivers, compiladores, flags, afinidad, temperatura cuando proceda, calentamiento y semillas. Repetir ejecuciones y reportar dispersión; no seleccionar solo mejores resultados. Separar tiempos de generación IA, validación, compilación y ejecución.

Pruebas: unitarias, contratos, propiedades, diferenciales, fuzzing de formato, regresiones, concurrencia, fallos de recursos, determinismo, compatibilidad y pruebas de compilación fallida. Seguridad: analizar amenazas de archivos maliciosos, referencias forjadas, desbordamientos, agotamiento, carreras, permisos y cadena de suministro. Formalizar invariantes y revisar preservación de tipos y propiedad durante optimización y generación nativa. Una suite PASS no constituye prueba absoluta de ausencia de vulnerabilidades.

## 13. Riesgos y decisiones pendientes

| Riesgo o incógnita | Tratamiento |
|---|---|
| RGB no mejora densidad por sí mismo | Comparar semánticas y codificaciones con iguales bits. |
| Matriz puede desperdiciar espacio o dificultar caché | Medir ocupación, localidad y alineación; evaluar regiones compactas. |
| GPU ISA y carga pueden ser propietarias | Estudiar documentación y rutas soportadas; declarar bloqueos. |
| Seguridad de dependencias y drivers | Base de confianza explícita y auditoría; sin excepciones silenciosas. |
| IA no genera bytes exactos de forma nativa | Gramática restringida, adaptador y entrenamiento experimental. |
| Grafo y referencias pueden aumentar peso | Medir costo de índices, tablas y metadatos. |
| Motor puede anular ahorro de frontend | Contabilizar distribución autónoma e incremental. |
| Paralelismo puede alterar resultados | Efectos explícitos, sincronización y pruebas diferenciales. |
| Archivo único puede facilitar corrupción global | Integridad por regiones, actualización atómica y recuperación. |
| Seguridad superior a Rust no demostrada | Definir comparación formal y amenazas adicionales. |

Pendientes de aprobación: nombre, gramática concreta, asignación de canales, perfil de contenedor, tipos y reglas de errores, implementación del motor, rutas de backend, política de firma, alcance del primer frontend y criterios cuantitativos finales. No inventar resultados ni afirmar novedad histórica sin investigación de precedentes (lenguajes visuales, dataflow, IR de compiladores, formatos binarios y sistemas de tipos).

## 14. Definición de éxito y siguiente paso

Éxito mínimo: un programa matricial canónico que compile a código nativo y ejecute correctamente, con rechazo verificable de estructuras y accesos inválidos. Éxito intermedio: composición de sistemas, CPU/GPU y generación IA medida. Éxito ambicioso: frontend completo en un archivo, seguridad formalizada, rendimiento competitivo y mejoras demostradas de expresión y peso. Éxito final no significa eliminar los límites físicos del hardware ni ampliar la computabilidad por cambiar de alfabeto; significa una representación y un ecosistema más adecuados para construir software mediante IA.

**Siguiente acción autorizable:** iniciar fase 00 y 01, consolidar la constitución y estudiar hardware y representaciones existentes antes de escribir el motor. No fijar opcodes ni implementar por iniciativa propia. El fundador aprueba cambios de alcance y excepciones; las leyes de seguridad no se relajan para alcanzar benchmarks.

## 15. Contexto para continuar en otra conversación

El proyecto nació de una cortina LED y la analogía con tarjetas perforadas: cada punto contiene información binaria. Se eligió RGB como unidad inicial, con cinco expresiones X,Y,R,G,B, jerarquía lógica recursiva, archivo único, seguridad de memoria estricta y ejecución nativa. Se descartó Python como intérprete del lenguaje y JPEG como transporte exacto. La matriz carta experimental demuestra capacidad de 25.245 MB a 300 dpi, no funcionalidad. La visión se amplió a frontends completos y colaboración entre IA mediante regiones, decisiones y relaciones. Toda cifra de ahorro anterior es hipotética. Este documento es la base de investigación, no evidencia de implementación. Continuar desde la fase 00, conservar leyes y registrar toda decisión nueva.
