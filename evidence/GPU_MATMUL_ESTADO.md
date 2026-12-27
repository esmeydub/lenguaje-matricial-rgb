# GPU — multiplicación de matrices MRG

**PASS local en ambas GPU físicas y en Vulkan por software.** La fuente [multiplicar_matrices.mrg](../examples/mrg_gpu/multiplicar_matrices.mrg) ejecuta el perfil MRGM0001. Consume matrices enteras U8 transportadas en u32 LE y produce un resultado exacto U32. La suite cubrió 12 formas con cuatro entradas por forma. Verificó además cuatro productos por la interfaz, el rechazo de 18 fuentes inválidas y seis llamadas inválidas.

## Método

AMD Ryzen 9 PRO 7940HS con afinidad a la CPU lógica 0, GCC 15.3.0 con `-O3 -march=native` y shaderc 2026.4-1 con `-O`. La RTX usó NVIDIA 550.163.01 y la Radeon usó RADV Mesa 26.1.6-1. El control CPU usa bloques y SIMD. Se comprobó que GCC vectoriza el bucle de columnas y emite `vpmulld`. La campaña final usa ese control.

Se tomaron 21 muestras por forma, con cinco calentamientos, semilla base 163001 y orden CPU/GPU alternado. En formas de hasta 64 filas se promediaron 16 llamadas CPU por muestra. Se comparó la salida completa entre CPU y GPU en cada ejecución. Una referencia escalar verificó todas las celdas en formas pequeñas y hasta 34 posiciones por ejecución en las demás, incluidas esquinas.

El total parte de las entradas en RAM y termina con la matriz de salida en RAM. Incluye copias del host a staging, subida de ambas entradas, cálculo, bajada de toda la matriz y sincronización. Las marcas Vulkan registran los tres intervalos del dispositivo. La preparación, compilación y validación inicial se miden aparte o quedan fuera. Las medianas de los tramos se calculan por separado. En la Radeon las copias pueden pasar entre buffers de la misma memoria física.

## RTX 2000 Ada

Tiempos en µs. La forma es M × K × N.

| Forma | CPU p50 | Subida p50 | Kernel p50 | Bajada p50 | GPU total p50 | GPU total p95 |
|---|---:|---:|---:|---:|---:|---:|
| 32 × 32 × 32 | 1.924 | 3.680 | 7.296 | 3.520 | 52.909 | 55.083 |
| 64 × 64 × 64 | 12.920 | 5.600 | 8.416 | 4.352 | 63.429 | 89.638 |
| 128 × 128 × 128 | 87.283 | 13.984 | 14.880 | 8.704 | 88.756 | 96.821 |
| 256 × 256 × 256 | 730.749 | 46.720 | 56.320 | 24.576 | 201.357 | 247.373 |
| 257 × 129 × 513 | 900.988 | 41.344 | 65.536 | 62.752 | 262.001 | 286.036 |
| 512 × 512 × 512 | 6290.153 | 163.776 | 391.168 | 86.016 | 844.051 | 965.739 |
| 768 × 768 × 768 | 21996.689 | 381.952 | 1269.760 | 197.952 | 2373.677 | 2628.684 |
| 1024 × 1024 × 1024 | 70311.798 | 673.440 | 2996.224 | 353.568 | 5010.928 | 6010.770 |

Compilación SPIR-V 114.10 ms, compilación CPU 64.52 ms, inicialización Vulkan 96.05 ms y RSS pico 159184 KiB. [Muestras y metadatos](GPU_MATMUL_DISCRETE.json).

## Radeon 780M

Tiempos en µs. La forma es M × K × N.

| Forma | CPU p50 | Subida p50 | Kernel p50 | Bajada p50 | GPU total p50 | GPU total p95 |
|---|---:|---:|---:|---:|---:|---:|
| 32 × 32 × 32 | 3.174 | 5.690 | 5.971 | 3.286 | 81.282 | 216.506 |
| 64 × 64 × 64 | 14.376 | 8.135 | 10.379 | 4.207 | 134.372 | 171.170 |
| 128 × 128 × 128 | 85.450 | 9.618 | 31.419 | 4.688 | 133.731 | 351.078 |
| 256 × 256 × 256 | 719.558 | 24.246 | 182.186 | 21.801 | 383.067 | 698.950 |
| 257 × 129 × 513 | 900.467 | 20.438 | 216.571 | 32.621 | 419.576 | 620.632 |
| 512 × 512 × 512 | 6704.961 | 64.963 | 1321.550 | 45.646 | 1783.050 | 3208.180 |
| 768 × 768 × 768 | 21988.493 | 122.592 | 4403.125 | 75.703 | 5467.473 | 8251.248 |
| 1024 × 1024 × 1024 | 70834.309 | 209.558 | 10408.496 | 124.236 | 12075.984 | 13495.682 |

Compilación SPIR-V 114.11 ms, compilación CPU 114.86 ms, inicialización Vulkan 64.83 ms y RSS pico 130188 KiB. [Muestras y metadatos](GPU_MATMUL_INTEGRATED.json).

## Resultado

Para matrices cuadradas de lado 32 y 64, la CPU terminó antes. A 128, la RTX y la CPU quedaron cerca en el total, con 88,76 µs y 87,28 µs. La primera forma cuadrada medida con ventaja total en ambas GPU fue 256 × 256 × 256. La forma rectangular 257 × 129 × 513 también favoreció a ambas GPU.

A 1.024, la RTX completó la solicitud en 5,01 ms frente a 70,31 ms de CPU, unas 14,0 veces más rápido. Su subida de 8 MiB tardó 673,44 µs y su bajada de 4 MiB tardó 353,57 µs en las marcas del dispositivo. En la Radeon, el total fue 12,08 ms frente a 70,83 ms en CPU, unas 5,9 veces más rápido. El producto realiza más cómputo por byte transferido conforme crece la dimensión K. En este corpus, las ganancias del kernel alcanzaron para compensar las copias y la sincronización desde el primer lado medido de 256.

El shader ocupa 2.940 bytes de SPIR-V. Para la mayor forma, el trabajo asignó 12 MiB en los buffers del dispositivo y 12 MiB en staging. Son asignaciones de este trabajo. Las muestras JSON incluyen RAM pico del proceso, tiempos de host, percentiles p50/p95/p99 y dispersión MAD.

## Reproducción

```bash
bash tests/gpu_matmul_verify.sh
bash tests/gpu_matmul_verify.sh discrete
bash tests/gpu_matmul_verify.sh integrated
taskset -c 0 backends/gpu/matmul/mrg bench examples/mrg_gpu/multiplicar_matrices.mrg --device discrete --record /tmp/mrg-matmul-rtx.json
taskset -c 0 backends/gpu/matmul/mrg bench examples/mrg_gpu/multiplicar_matrices.mrg --device integrated --record /tmp/mrg-matmul-radeon.json
bash tests/gpu_vector_verify.sh
bash tests/gpu_reduction_verify.sh
bash tests/cpu_canonical_verify.sh
bash tests/verify.sh
```

El [manifiesto](GPU_MATMUL_MANIFEST.sha256) enumera este bloque. Los hashes de los 539 archivos preexistentes se comprobaron byte por byte.
