# Reducción en una GPU NVIDIA desde el SDK

Desde la raíz del proyecto, con un vector de entrada de palabras u32 little-endian:

```bash
sdk/mrg data-run examples/mrg_gpu/reducir_suma.mrg total.bin vector.u32 --backend discrete
```

`discrete` solicita una GPU dedicada. Para MRGR0001 el SDK utiliza el lanzador que detecta NVIDIA y aísla el manifiesto de su controlador Vulkan cuando corresponde. Las selecciones explícitas del cargador Vulkan se respetan. La salida se escribe en una ruta nueva y contiene el total u64 y el estado u32 en little-endian. La misma ruta se usa desde Python con `Client.run_data(..., backend="discrete")`.

`--backend auto` conserva la selección CPU/GPU por costos. Si la política elige una GPU dedicada para MRGR0001, el SDK solo aplica el ICD de NVIDIA si expone el mismo dispositivo y la misma versión de controlador elegidos por el selector. El aislamiento se limita al proceso de cómputo. Si la ejecución falla, la política conserva el retorno a CPU. Con la calibración actual, la reducción elige CPU en el rango admitido. Las opciones `cpu`, `integrated` y `software` conservan sus rutas.

```bash
bash tests/sdk_nvidia_reduction_verify.sh
bash tests/sdk_nvidia_reduction_verify.sh --backend software
bash tests/sdk_nvidia_reduction_verify.sh --backend discrete
python3 -B tests/sdk_heterogeneous_reduction.py
python3 -B tests/sdk_heterogeneous_reduction.py --nvidia
```

La última prueba usa una decisión GPU de prueba para ejecutar la reducción real en NVIDIA. También induce un fallo en esa ruta y comprueba el retorno a CPU.
