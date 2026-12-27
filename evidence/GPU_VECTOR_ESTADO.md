# GPU — suma vectorial MRG y comparación local

**PASS local en dos GPU físicas.** La fuente [suma_vectores.mrg](../examples/mrg_gpu/suma_vectores.mrg) se decodificó a IR y produjo un shader Vulkan SPIR-V y una referencia CPU C optimizada. El ensayo Vulkan en software también pasó. Se verificaron 15 rechazos de fuente y cinco casos de la interfaz, incluidos salida existente, longitud incorrecta y vector vacío. La campaña funcional cubrió diez tamaños por dispositivo, con tres entradas dinámicas por tamaño. La campaña de rendimiento comprobó cada salida y cada calentamiento contra una referencia independiente en ambas GPU.

## Método

AMD Ryzen 9 PRO 7940HS, una CPU lógica con afinidad 0, GCC 15.3.0 con `-O3 -march=native` y shaderc 2026.4-1 con `-O`. Se probaron NVIDIA RTX 2000 Ada Generation Laptop GPU con driver 550.163.01 y AMD Radeon 780M con RADV Mesa 26.1.6-1. La semilla base es 161001. Para cada tamaño y dispositivo se registraron 21 muestras, descartando cinco calentamientos. El orden CPU/Vulkan se alternó. Se verificó la corrección fuera de los intervalos medidos. Por debajo de 16.384 elementos el tiempo CPU es el promedio de 64 llamadas por muestra sobre los mismos datos de esa muestra, para reducir el peso del reloj.

Las marcas Vulkan separan subida, kernel y bajada, incluidos los límites de sincronización de cada tramo. El total de pared incluye la copia del host hacia staging, envío, espera y copia de la salida a memoria del host. La salida queda materializada en los dos caminos. La compilación, la creación del dispositivo y la preparación del trabajo se registran por separado. Para cada tamaño se vuelven a cargar ambas entradas y a bajar la salida, con 8 bytes por elemento en cada dirección. En la Radeon integrada, las copias son entre buffers y pueden compartir la RAM física. En ambos casos el staging fue visible, coherente y cacheado para el host.

## RTX 2000 Ada

Medianas en µs, salvo la columna p95 del total.

| Elementos | CPU | Subida | Kernel | Bajada | GPU total p50 | GPU total p95 |
|---:|---:|---:|---:|---:|---:|---:|
| 128 | 0.014 | 3.424 | 6.528 | 3.712 | 50.594 | 56.596 |
| 1.024 | 0.107 | 3.456 | 6.432 | 3.488 | 47.048 | 47.820 |
| 16.384 | 2.175 | 13.280 | 6.688 | 13.280 | 79.098 | 97.713 |
| 65.536 | 10.009 | 46.720 | 6.144 | 44.640 | 165.069 | 205.265 |
| 262.144 | 50.555 | 170.752 | 10.240 | 171.136 | 594.784 | 960.971 |
| 1.048.576 | 643.896 | 681.536 | 24.576 | 692.512 | 2704.257 | 4312.290 |
| 4.194.304 | 2236.742 | 2756.768 | 295.936 | 2737.152 | 16102.894 | 19657.424 |

Compilación SPIR-V 114.48 ms, compilación del objeto CPU 64.61 ms, inicialización Vulkan 104.31 ms y RSS pico del proceso 292676 KiB. [Muestras y metadatos](GPU_VECTOR_DISCRETE.json).

## Radeon 780M

Medianas en µs, salvo la columna p95 del total.

| Elementos | CPU | Subida | Kernel | Bajada | GPU total p50 | GPU total p95 |
|---:|---:|---:|---:|---:|---:|---:|
| 128 | 0.013 | 6.492 | 3.166 | 4.528 | 62.868 | 90.219 |
| 1.024 | 0.360 | 5.650 | 3.206 | 3.486 | 87.664 | 114.695 |
| 16.384 | 1.774 | 9.498 | 5.770 | 6.091 | 93.966 | 100.118 |
| 65.536 | 8.937 | 24.165 | 14.627 | 22.803 | 270.587 | 361.538 |
| 262.144 | 41.247 | 65.203 | 58.551 | 68.369 | 458.740 | 2278.760 |
| 1.048.576 | 470.802 | 212.804 | 230.157 | 236.529 | 1923.805 | 2828.581 |
| 4.194.304 | 2109.473 | 908.606 | 913.134 | 910.169 | 12404.515 | 14501.152 |

Compilación SPIR-V 114.21 ms, compilación del objeto CPU 32.43 ms, inicialización Vulkan 67.89 ms y RSS pico del proceso 209924 KiB. [Muestras y metadatos](GPU_VECTOR_INTEGRATED.json).

## Resultado

No hubo cruce a favor de GPU en el tiempo total con estos tamaños. Para 1.048.576 elementos, la RTX completó el tramo del kernel en 24,58 µs. La CPU tomó 643,90 µs y el recorrido Vulkan completo tomó 2,70 ms. El kernel de la RTX fue unas 26 veces más rápido en ese tamaño. El total con transferencias fue unas 4,2 veces más lento. La Radeon tardó 1,92 ms de extremo a extremo frente a 470,80 µs de su campaña en CPU. Para 4.194.304 elementos, la Radeon tuvo el menor tiempo total de las dos GPU, 12,40 ms, frente a 2,11 ms en la CPU de su campaña.

El shader produjo 1.664 bytes de SPIR-V. En el mayor tamaño, la memoria asignada para entradas y salida del dispositivo fue de 64 MiB y staging usó otros 64 MiB. Estas cifras son asignaciones Vulkan del trabajo. El RSS incluye el arnés y el controlador. Las muestras JSON muestran cada fase, incluidas las copias de host, el envío y la espera, los p50/p95/p99, la MAD y los tiempos de preparación. Las medianas de cada fase se calculan por separado.

Con memoria de staging sin preferencia por caché del host, el ensayo exploratorio tardó 183,52 ms y 162,50 ms de extremo a extremo para el mayor tamaño en RTX y Radeon. La campaña registrada usa memoria cacheada cuando está disponible. La elección de memoria explica por qué la ruta de transferencia es una parte del backend que debe medirse junto con el kernel.

## Reproducción y regresión

```bash
bash tests/gpu_vector_verify.sh
bash tests/gpu_vector_verify.sh discrete
bash tests/gpu_vector_verify.sh integrated
taskset -c 0 backends/gpu/mrg bench examples/mrg_gpu/suma_vectores.mrg --device discrete --record /tmp/gpu-vector-discrete.json
taskset -c 0 backends/gpu/mrg bench examples/mrg_gpu/suma_vectores.mrg --device integrated --record /tmp/gpu-vector-integrated.json
bash tests/cpu_canonical_verify.sh
bash tests/verify.sh
```

La regresión CPU canónica pasó. Los comandos físicos requieren acceso al dispositivo. Se comprobó la salida 77 en el entorno aislado que solo enumeraba llvmpipe. Se verificaron los SHA-256 de los 508 archivos preexistentes. El [manifiesto](GPU_VECTOR_MANIFEST.sha256) enumera los archivos nuevos y permite retirar este bloque de forma aislada.
