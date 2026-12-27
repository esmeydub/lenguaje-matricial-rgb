# Reducción MRG en GPU

El backend ejecuta la operación de suma total de [MRGR0001](../../../spec/MRGR0001.md). Requiere Linux x86-64, Python 3.10 o posterior, GCC, glslc y Vulkan 1.2 con una cola de cómputo y timestamps. El dispositivo predeterminado es una GPU física. La selección también admite `--device discrete`, `--device integrated` y `--device software`.

```bash
backends/gpu/reduction/mrg run examples/mrg_gpu/reducir_suma.mrg datos.u32 /tmp/total.bin
bash tests/gpu_reduction_verify.sh discrete
taskset -c 0 backends/gpu/reduction/mrg bench examples/mrg_gpu/reducir_suma.mrg --device discrete --record /tmp/reduccion.json
```

La entrada es un archivo binario u32 LE. El destino debe ser nuevo. La salida se puede leer con Python mediante `struct.unpack("<QI", datos)`. El subcomando `bench` verifica el resultado contra C e instrumenta subida, reducción, bajada y recorrido completo. La suite sin argumento usa Vulkan en software.
