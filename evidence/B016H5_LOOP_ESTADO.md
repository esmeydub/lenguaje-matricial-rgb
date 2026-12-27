# B016-H5 — Optimización del ciclo de lectura invariante

El compilador experimental `b016h5_loop` reutiliza el decodificador H4-E, la validación de propiedad y el asignador de H4-D. Aplica la transformación al plan validado, con los slots físicos ya asignados. El formato `.mrg`, la ABI y los compiladores históricos conservan sus definiciones.

## Contrato de la transformación

La sustitución se aplica a ciclos de dos o más vueltas si el cuerpo toma un préstamo de lectura, lee de él con un índice capturado e inmutable, termina el mismo préstamo y devuelve el valor leído. Así la dirección y el valor son iguales en cada iteración y no hay escrituras ni llamadas dentro del tramo sustituido. El código nuevo ejecuta una lectura comprobada y carga el combustible total en dos pasos.

- Cobra tres unidades antes de comprobar el índice. Corresponden a entrar en la primera vuelta, tomar el préstamo y ejecutar la lectura.
- Si la lectura es válida, cobra una unidad por el cierre del primer préstamo y cuatro por cada vuelta restante.
- El código posterior conserva sus propios cargos y su limpieza. En `entry-7`, con índice inválido, combustible de 4 unidades produce agotamiento y de 5 produce error de límites. Con índice válido, 16.386 unidades agotan el presupuesto y 16.387 permiten completar el programa.

La auditoría usa el ELF H4-E como referencia estructural, comprueba las formas autorizadas en el archivo RGB y coteja todo el código fuera de las sustituciones, incluidos los destinos al reubicar saltos y llamadas. Dentro de cada sustitución verifica los cargos exactos, la comprobación de límites, las ubicaciones del índice y el valor, y la salida al código original. Después se comprueban las salidas con el intérprete independiente.

## Validación y nueva comparación

**PASS local.** Se compararon 18.184 vectores en 44 programas, con 36.368 ejecuciones nativas entre el compilador estable y el optimizado. Los casos incluyen 0, 1, 2, 17 y 4.096 vueltas, un ciclo anidado, préstamos, capturas y bucles que conservan su implementación por escribir en memoria, depender de la vuelta anterior o devolver otro valor. La auditoría rechazó tres alteraciones de combustible o de salto. La comparación adicional entre las cuatro implementaciones verificó 1.160 vectores y 20 entradas parciales.

Las cuatro implementaciones usaron el mismo arnés H5, con 128 muestras por perfil e implementación, cuatro calentamientos por proceso de lote y orden rotado. Cada lote midió ocho pases de 512 entradas. Se fijó la CPU lógica 0 del AMD Ryzen 9 PRO 7940HS. Los datos, las versiones de herramientas, la configuración, las muestras y el RSS pico están en [B016H5_LOOP_MEDICIONES.json](B016H5_LOOP_MEDICIONES.json).

| Perfil | Implementación | p50 (ns/op) | p95 (ns/op) | p99 (ns/op) | MAD (ns/op) |
|---|---|---:|---:|---:|---:|
| Éxitos | MRG H4-E | 9765.038 | 9896.567 | 11918.538 | 11.600 |
| Éxitos | MRG optimizado | 13.032 | 13.103 | 32.470 | 0.003 |
| Éxitos | C -O3 | 1.436 | 5.293 | 5.298 | 0.005 |
| Éxitos | Rust opt=3 | 1.230 | 3.043 | 3.045 | 0.005 |
| Mixto | MRG H4-E | 7402.239 | 8270.753 | 8845.970 | 261.349 |
| Mixto | MRG optimizado | 12.523 | 13.443 | 27.921 | 1.054 |
| Mixto | C -O3 | 1.913 | 4.574 | 5.975 | 0.164 |
| Mixto | Rust opt=3 | 1.777 | 5.834 | 5.900 | 0.197 |

En lotes exitosos, la mediana de MRG pasó de **9,77 µs a 13,03 ns**, una aceleración de **749×** en este ciclo. En el perfil mixto fue de **591×**. C y Rust siguieron siendo **9,08×** y **10,59×** más rápidos que MRG optimizado en el perfil exitoso. El perfil MRG aún ejecuta la inicialización de la región, las comprobaciones y la limpieza. El benchmark incluye una llamada y el cálculo del checksum en los cuatro casos.

| Implementación | Compilación p50 (ms) | ELF completo (B) | ELF stripped (B) | Proceso exitoso p50 (µs) |
|---|---:|---:|---:|---:|
| MRG H4-E | 3.744 | 8696 | 4448 | 184.19 |
| MRG optimizado | 3.745 | 8616 | 4368 | 174.99 |
| C -O3 | 28.129 | 1112 | 840 | 174.08 |
| Rust opt=3 | 55.278 | 1144 | 848 | 173.57 |

En el proceso completo se conserva el costo de arrancar un ELF y transportar la entrada y salida. El RSS pico observado para los procesos autónomos estuvo entre 1.464 y 1.488 KiB. El tiempo de compilación de MRG mide la emisión hasta el ELF candidato. La auditoría del par ocurre aparte.

## Uso

Desde la raíz del proyecto.

```bash
bash benchmarks/h5_loop/build.sh FUENTE.mrg DESTINO.elf
bash tests/b016h5_loop_verify.sh
bash tests/b016h5_loop_verify.sh --record /tmp/b016h5-loop-otra-campana.json
```

El script de compilación publica el ELF en un destino nuevo después de comprobarlo. La medición también requiere una ruta nueva. El manifiesto enumera todos los archivos de este bloque que se pueden retirar para revertirlo.
