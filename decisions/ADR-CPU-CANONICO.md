# Consolidación de la ruta CPU del perfil integrado

**Base.** B016-H4-D, B016-H4-E, B016-H5 y B016-H5-LOOP. **Plan R2.** Transición A4 hacia A5/M3. **Leyes aplicadas.** L04, L05, L14–L19 y R29.

`backends/cpu/mrg compile` es el punto de entrada canónico de fuente MRGE0001 a ELF. Cargo descubre un ejecutable interno en `src/bin`. Ese ejecutable reutiliza por ruta el decodificador H4-E y el generador de candidatos de H5-LOOP, que incorpora el validador, el asignador y el emisor probados. No se exportan módulos de los ejemplos como API del paquete.

| Etapa | Dependencia |
|---|---|
| Captura de fuente y publicación | Controlador `backends/cpu/mrg` y publicación atómica de H4-E. |
| Fuente a IR | Decodificador MRGE0001 de H4-E y validación integrada de H4-D. |
| Asignación y x86-64 | Asignación por vida útil de H4-D, optimización H5-LOOP y emisor H4-C2. |
| ELF | Arranque, script de enlace H4-E y herramientas GNU. |
| Comprobación de ELF | Referencia H4-E, auditoría por pares H5-LOOP e intérprete independiente H4-E. |

El controlador toma una copia acotada de un archivo regular y pasa la misma fuente a ambos compiladores y a los verificadores. Las dos emisiones y el chequeo se hacen en temporales. Solo se publica el byte a byte comprobado tras pasar la auditoría estructural y la comparación de ejecución. La publicación crea un destino con permisos de ejecución de forma atómica y falla si el nombre ya existe.

Los comandos versionados y sus manifiestos siguen sirviendo como evidencia y regresión. Para mantener una sola implementación, la integración incorpora los módulos ya probados por ruta privada. La construcción de una referencia H4-E encarece la compilación canónica. Las mediciones de emisión de H5 no incluyen esta ruta completa con auditoría.

La optimización reduce trabajo en ciclos con lectura invariante del perfil integrado. Sus pruebas cubren la conservación de combustible, límites y comportamiento del programa. La entrega consolida la etapa CPU de R2. GPU y NPU quedan fuera de esta integración.
