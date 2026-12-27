# Backend GPU de Matricial RGB

Implementa [MRGV0001](../../spec/MRGV0001.md) con Vulkan compute y SPIR-V en Linux x86-64. Requiere Python 3.10 o posterior, GCC, glslc, encabezados y cargador Vulkan y un controlador Vulkan 1.2 con cola de cómputo y timestamps.

```bash
backends/gpu/mrg run examples/mrg_gpu/suma_vectores.mrg a.u32 b.u32 /tmp/suma.bin
bash tests/gpu_vector_verify.sh discrete
backends/gpu/mrg bench examples/mrg_gpu/suma_vectores.mrg --device discrete --record /tmp/gpu-vector.json
```

El comando `run` recibe dos archivos de u32 little-endian de la misma longitud. Guarda pares `valor, estado` en un destino nuevo. El modo predeterminado elige GPU física con preferencia por una discreta. Se puede pedir `--device integrated`, `--device discrete` o `--device software` de forma explícita. Si el tipo solicitado no está disponible, el comando devuelve 77. La suite sin argumento usa Vulkan en software para equipos de CI. Los perfiles de GPU y CPU tienen identificadores de fuente distintos y rutas de publicación independientes.

`bench` mide el C generado con `-O3 -march=native`, la compilación SPIR-V, la creación del pipeline y la latencia Vulkan en tres intervalos del dispositivo. También mide el total de pared con las copias del host, el envío, la espera y la lectura del resultado. El informe conserva las muestras, dispersión, memoria asignada y tamaño de carga. En una GPU integrada, los buffers pueden usar la misma memoria física. Las transferencias del benchmark siguen siendo copias explícitas entre buffers.
