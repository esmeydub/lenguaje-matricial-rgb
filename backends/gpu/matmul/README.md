# Producto de matrices MRG en GPU

El backend ejecuta [MRGM0001](../../../spec/MRGM0001.md) mediante Vulkan compute en Linux x86-64. Requiere Python 3.10 o posterior, GCC, glslc y Vulkan 1.2 con una cola de cómputo y timestamps. El destino predeterminado es una GPU física. Los valores admitidos para `--device` incluyen `discrete`, `integrated` y `software`.

```bash
backends/gpu/matmul/mrg run examples/mrg_gpu/multiplicar_matrices.mrg 2 3 4 a.u32 b.u32 /tmp/c.u32
bash tests/gpu_matmul_verify.sh
backends/gpu/matmul/mrg bench examples/mrg_gpu/multiplicar_matrices.mrg --device discrete --record /tmp/mrg-matmul.json
```

En el ejemplo, los archivos de entrada contienen 6 y 12 palabras u32 LE, respectivamente. El archivo nuevo contiene 8 palabras u32 LE ordenadas por fila. Las entradas representan valores U8 y el resultado usa el rango U32. La prueba sin argumento usa Vulkan en software.
