# Fase 11 — Contrato de expedición CPU/GPU

El selector recibe una fuente MRG del perfil MRGV0001, MRGR0001 o MRGM0001, los buffers locales del host y su geometría. Verifica la fuente con el decodificador de ese perfil. La política decide el destino sin alterar los valores, estados ni las reglas de memoria. Los archivos existentes de CPU y de GPU siguen siendo las referencias versionadas de implementación.

| Perfil | Medida de cómputo | Subida por solicitud | Bajada por solicitud |
|---|---:|---:|---:|
| MRGV0001 | N | 8 × N | 8 × N |
| MRGR0001 | N | 4 × N | 12 |
| MRGM0001 | M × K × N | 4 × (M × K + K × N) | 4 × M × N |

Las estimaciones exactas del corpus reutilizan la mediana de pared. Cuando no hay una fila exacta, se interpolan cómputo por operaciones, subida y bajada por sus bytes y el costo residual por tráfico. Para matrices se toman las formas cuadradas como base de interpolación y se usa la medición rectangular donde coincide su forma. Los tamaños por debajo del primer punto usan el costo del primer punto. Las predicciones se limitan al rango funcional de cada perfil. Estas curvas son aproximaciones para datos en RAM.

El costo GPU por lote agrega una sola vez la compilación de SPIR-V y del arnés, la inicialización, la preparación de buffers y una reserva de detección. Se agrega una vez por solicitud el recorrido completo con copias y sincronización. El modelo aplica un margen del 20 % sobre la predicción CPU y exige que el presupuesto cubra buffers de entrada, salida, staging y parciales. La validación de la asignación Vulkan comprueba el tamaño real antes de enviar el trabajo. El límite presupuestario abarca los buffers del trabajo, excluida la memoria privada del controlador.

El plan muestra costos candidatos y motivo. La ejecución devuelve el destino utilizado y tiempos observados. Si no hay una GPU calibrada y accesible, se ejecuta CPU. La CPU usa el mismo programa y contrato. El planificador deja para otra fase la residencia de datos entre operaciones distintas y la recalibración para hardware nuevo.
