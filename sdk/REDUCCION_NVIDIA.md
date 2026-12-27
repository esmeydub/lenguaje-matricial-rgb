# Reducción en una GPU NVIDIA desde el SDK

Desde la raíz del proyecto, con un vector de entrada de palabras u32 little-endian:

```bash
sdk/mrg data-run examples/mrg_gpu/reducir_suma.mrg total.bin vector.u32 --backend discrete
```

`discrete` solicita una GPU dedicada. Para MRGR0001 el SDK utiliza el lanzador que detecta NVIDIA y aísla el manifiesto de su controlador Vulkan cuando corresponde. Las selecciones explícitas del cargador Vulkan se respetan. La salida se escribe en una ruta nueva y contiene el total u64 y el estado u32 en little-endian. La misma ruta se usa desde Python con `Client.run_data(..., backend="discrete")`.

`--backend auto` conserva la selección CPU/GPU por costos. Las opciones `cpu`, `integrated` y `software` conservan sus rutas.

```bash
bash tests/sdk_nvidia_reduction_verify.sh
bash tests/sdk_nvidia_reduction_verify.sh --backend software
bash tests/sdk_nvidia_reduction_verify.sh --backend discrete
```
