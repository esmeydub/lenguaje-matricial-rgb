# MRG 0.1.0-experimental.2

Versión experimental con selección automática del controlador NVIDIA para la reducción MRGR0001. Conserva Apache-2.0 y los formatos de archivo y ABI de [0.1.0-experimental.1](../0.1.0-experimental.1/README.md).

## Reducción en NVIDIA

Desde la raíz del proyecto:

```bash
backends/gpu/reduction_auto/mrg verify examples/mrg_gpu/reducir_suma.mrg
backends/gpu/reduction_auto/mrg run examples/mrg_gpu/reducir_suma.mrg entrada.u32 total.bin
```

La ruta nueva comprueba la GPU NVIDIA mediante una sonda y aísla el manifiesto Vulkan en el proceso que ejecuta la reducción. Respeta las selecciones explícitas. La ruta y el SDK originales de la versión anterior siguen disponibles. `sdk/mrg --version` identifica esa interfaz del SDK, y la etiqueta del repositorio identifica este corte.

Antes de la corrección se reprodujeron esperas en `vkCreateDevice`. El [informe](../../evidence/NVIDIA_REDUCTION_ESTADO.md) registra los controles, el alcance y los límites. La salida sigue siendo un total u64 y un estado u32 little-endian.

```bash
bash tests/nvidia_reduction_auto_verify.sh
bash tests/nvidia_reduction_auto_verify.sh --device software
bash tests/nvidia_reduction_auto_verify.sh --device nvidia --count 24
bash tests/verify.sh
```
