# Reducción MRGR con selección automática de NVIDIA

La interfaz tiene los mismos subcomandos `run`, `verify` y `bench` que el backend original de reducción. En Linux, para los destinos `gpu` y `discrete`, busca manifiestos NVIDIA en las rutas estándar del cargador Vulkan. Solo aísla un manifiesto después de que una sonda comprueba que expone una GPU NVIDIA discreta mediante el controlador propietario y que cumple los requisitos Vulkan de la reducción.

```bash
backends/gpu/reduction_auto/mrg verify examples/mrg_gpu/reducir_suma.mrg
backends/gpu/reduction_auto/mrg run examples/mrg_gpu/reducir_suma.mrg vector.u32 total.bin
```

El ABI de [MRGR0001](../../../spec/MRGR0001.md) sigue vigente. El cliente recibe un total u64 y un estado u32, ambos little-endian. La selección ocurre en el entorno del subproceso y respeta las variables de selección explícita que ya tenga el usuario. Si ninguna sonda identifica un NVIDIA compatible se conserva el descubrimiento del cargador. Software, integrada y vectores vacíos conservan su ruta previa.

Los tiempos máximos de pared por ejecución del backend son 25 s para `run`, 65 s para `verify` y 135 s para `bench`. Una reducción con NVIDIA aislada puede reintentarse una sola vez ante timeout o dispositivo perdido al crear el dispositivo lógico. El resultado queda en un temporal hasta que termina el cálculo y se publica en un nombre nuevo. El cargador admite seleccionar manifiestos con `VK_DRIVER_FILES`. [Documentación de Khronos](https://github.com/KhronosGroup/Vulkan-Loader/blob/main/docs/LoaderDriverInterface.md).
