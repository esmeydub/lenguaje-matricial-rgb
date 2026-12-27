# M01 — Semántica espacial

**Base** B016-H4-C1, con codificación regional B007 y directorio B008 como antecedentes. **Estado** PASS local del experimento M01. **Continuidad** M02 debe especificar interfaces de región antes de consolidar la integración regional. La puerta M1 de H4-E requiere también el contrato inicial de M02.

**Hipótesis.** Una relación espacial normativa puede reemplazar una referencia explícita. El experimento mide ese ahorro y contabiliza el costo total de conservar la matriz.

**Protocolo.** Ejecutar bash tests/m01_verify.sh desde la raíz. Se genera un corpus determinista de 1, 16 y 128 pares código/dato con idénticos valores y dependencias en los tres perfiles. Cada disposición se mide en denso y disperso. En disperso cada grupo tiene separación horizontal y vertical y el raster se materializa completo. El control lineal conserva los mismos registros tipados, aristas y píxeles útiles en orden lineal. La comparación entre los perfiles 1 y 2 mantiene el mismo raster y aísla la eliminación del ID explícito. Se registran 31 muestras por combinación, con orden de medición rotado y una decodificación previa por perfil. La latencia abarca decodificación, validación y evaluación del grafo en Python. Entorno observado: CPython 3.14.10, Ryzen 9 PRO 7940HS, Linux 7.0.10-jah-24.6 x86-64.

## Resultado local

Los tres perfiles produjeron el mismo grafo y resultados para las seis combinaciones del corpus. Pasaron 26 rechazos, incluidos límites, solapamiento, tipos, dependencias, huecos con contenido, relocalización fuera del raster e intercambio de operandos que reconstruye un grafo distinto. El traslado permitido mantuvo IDs, dependencias cruzadas y resultados.

Cada celda da bytes totales y latencia p50/p95 en microsegundos. Los tiempos son observaciones de una ejecución local del prototipo.

| Pares | Disposición | Lineal | Espacial explícito | Espacial geométrico | Bytes de huecos |
|---:|---|---:|---:|---:|---:|
| 1 | Densa | 38 · 6.6/10.1 | 46 · 8.5/13.0 | 44 · 8.7/13.7 | 0 |
| 1 | Dispersa | 38 · 6.6/6.9 | 226 · 22.2/24.0 | 224 · 22.2/24.7 | 180 |
| 16 | Densa | 428 · 69.0/72.6 | 556 · 94.9/112.6 | 524 · 96.4/99.2 | 0 |
| 16 | Dispersa | 428 · 70.1/96.9 | 3436 · 333.8/428.0 | 3404 · 335.2/417.8 | 2880 |
| 128 | Densa | 3340 · 538.4/656.3 | 4364 · 756.4/1129.7 | 4108 · 760.3/936.7 | 0 |
| 128 | Dispersa | 3340 · 556.7/713.8 | 27404 · 2762.6/3368.4 | 27148 · 2747.3/3526.8 | 23040 |

**Decisión.** La regla geométrica reemplaza dos bytes por región de código, con un costo de ubicación de ocho bytes por pareja frente al control lineal. El saldo observado es de seis bytes adicionales por pareja densa y de seis bytes más el relleno por pareja dispersa. La validación geométrica tampoco mostró una ventaja de latencia sobre el control lineal en esta ejecución. Mantener la regla de adyacencia como hipótesis experimental y usar IDs explícitos como referencia en el diseño de interfaces M02. La comparación caracteriza este raster denso en disco y este prototipo, con una carga semántica definida. Los resultados podrán variar con un formato disperso, otra carga o un validador de producción.

**Trazabilidad.** M01 prueba que X/Y puede determinar un operando verificable, registra el costo de hacerlo en el corpus y especifica qué movimientos conservan su significado. La investigación de la representación permanece aislada del backend nativo.
