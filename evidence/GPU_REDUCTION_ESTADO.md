# GPU — reducción vectorial MRG

**PASS local en la RTX 2000 Ada y la Radeon 780M.** [reducir_suma.mrg](../examples/mrg_gpu/reducir_suma.mrg) suma un vector U24 en un escalar u64 y devuelve un estado. Las pruebas pasaron también con llvmpipe en software. Cada suite cubrió ocho casos de la interfaz, 15 fuentes rechazadas, tres llamadas rechazadas y 12 tamaños funcionales con cinco entradas por tamaño. La campaña de rendimiento verificó todos los resultados, incluidos los calentamientos.

## Método

AMD Ryzen 9 PRO 7940HS, afinidad a la CPU lógica 0, GCC 15.3.0 con `-O3 -march=native`, shaderc 2026.4-1 con `-O`. La RTX usó NVIDIA 550.163.01 y la Radeon usó RADV Mesa 26.1.6-1. Por tamaño se tomaron 21 muestras después de cinco calentamientos. El orden CPU/GPU se alternó y se usaron entradas dinámicas iguales. Para tamaños menores de 16.384 elementos se promediaron 64 llamadas CPU por muestra para reducir el peso del reloj.

Cada solicitud Vulkan mueve el vector desde RAM al buffer de entrada y devuelve solo 12 bytes. Las marcas de dispositivo delimitan subida, uno o dos despachos con sus barreras y bajada. El total de pared incluye las copias del host, el envío, la espera y la lectura final. Compilación, inicialización y preparación del trabajo se guardaron fuera del intervalo. La GPU integrada puede compartir RAM física con el host. Sus cifras de transferencia corresponden a las copias explícitas entre buffers.

## RTX 2000 Ada

Tiempos en µs.

| Elementos | CPU p50 | Subida p50 | Kernel p50 | Bajada p50 | GPU total p50 | GPU total p95 |
|---:|---:|---:|---:|---:|---:|---:|
| 128 | 0.008 | 2.880 | 7.424 | 3.136 | 48.812 | 55.885 |
| 1.024 | 0.054 | 3.168 | 13.120 | 3.104 | 54.723 | 57.348 |
| 16.384 | 0.872 | 8.256 | 13.344 | 3.360 | 64.140 | 68.608 |
| 65.536 | 3.327 | 26.400 | 14.336 | 3.200 | 89.287 | 95.760 |
| 262.144 | 13.325 | 87.552 | 25.600 | 3.232 | 177.583 | 189.025 |
| 1.048.576 | 61.526 | 334.688 | 41.984 | 3.392 | 583.355 | 1001.289 |
| 4.194.304 | 405.210 | 1349.184 | 59.392 | 3.520 | 2509.280 | 4314.038 |

Compilación SPIR-V 114.10 ms, objeto CPU 32.33 ms, inicialización Vulkan 86.69 ms y RSS pico del proceso 162508 KiB. [Muestras y metadatos](GPU_REDUCTION_DISCRETE.json).

## Radeon 780M

Tiempos en µs.

| Elementos | CPU p50 | Subida p50 | Kernel p50 | Bajada p50 | GPU total p50 | GPU total p95 |
|---:|---:|---:|---:|---:|---:|---:|
| 128 | 0.016 | 6.251 | 4.929 | 4.488 | 78.968 | 106.840 |
| 1.024 | 0.050 | 5.330 | 9.538 | 4.648 | 67.236 | 69.360 |
| 16.384 | 0.791 | 7.293 | 10.099 | 4.488 | 75.271 | 80.672 |
| 65.536 | 3.106 | 13.665 | 17.192 | 4.568 | 101.721 | 112.702 |
| 262.144 | 12.664 | 39.635 | 46.167 | 8.456 | 227.377 | 308.209 |
| 1.048.576 | 50.384 | 117.543 | 97.865 | 13.385 | 447.099 | 2531.390 |
| 4.194.304 | 490.020 | 454.503 | 241.859 | 17.513 | 1960.890 | 2877.641 |

Compilación SPIR-V 114.07 ms, objeto CPU 32.46 ms, inicialización Vulkan 73.70 ms y RSS pico del proceso 129280 KiB. [Muestras y metadatos](GPU_REDUCTION_INTEGRATED.json).

## Resultado

La GPU no alcanzó a la CPU en el total para ninguno de los siete tamaños. Para 4.194.304 elementos, el kernel RTX tardó 59,39 µs frente a 405,21 µs en CPU, unas 6,8 veces más rápido en cálculo. Subir los 16 MiB tomó 1,35 ms en el intervalo del dispositivo y el total llegó a 2,51 ms. La Radeon tardó 1,96 ms de extremo a extremo frente a 0,49 ms en CPU en su campaña. La bajada de un escalar redujo el volumen de salida, pero el resultado todavía depende del costo de cargar el vector y esperar el trabajo.

El shader SPIR-V ocupa 3.976 bytes. En la mayor carga, Vulkan asignó 16.810.000 bytes locales al trabajo, incluidos los parciales, y aproximadamente 16 MiB adicionales de staging. Estas cantidades no son una lectura global de VRAM. Las tasas p50/p95/p99, la MAD y la separación de copias host, envío y espera constan en los datos crudos. Las medianas por fase se calculan por separado.

## Reproducción

```bash
bash tests/gpu_reduction_verify.sh
bash tests/gpu_reduction_verify.sh discrete
bash tests/gpu_reduction_verify.sh integrated
taskset -c 0 backends/gpu/reduction/mrg bench examples/mrg_gpu/reducir_suma.mrg --device discrete --record /tmp/mrg-reduction-rtx.json
taskset -c 0 backends/gpu/reduction/mrg bench examples/mrg_gpu/reducir_suma.mrg --device integrated --record /tmp/mrg-reduction-radeon.json
bash tests/gpu_vector_verify.sh
bash tests/cpu_canonical_verify.sh
bash tests/verify.sh
```

Se comprobaron las regresiones de la suma vectorial y del backend CPU canónico, y los SHA-256 de los 524 archivos preexistentes. El [manifiesto](GPU_REDUCTION_MANIFEST.sha256) enumera los archivos nuevos.
