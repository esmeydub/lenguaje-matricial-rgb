# Selección automática CPU/GPU de MRG

El comando de fase 11 lee una fuente RGB y elige CPU o GPU para la suma vectorial, la reducción y el producto de matrices. La decisión usa la geometría, el volumen de entrada y salida, el cómputo medido y el costo de iniciar el backend. La salida binaria usa el contrato del perfil de entrada. El comando escribe un JSON con la decisión, la razón y los tiempos. El archivo binario de salida debe ser nuevo.

```bash
backends/heterogeneous/mrg plan examples/mrg_gpu/multiplicar_matrices.mrg --shape 1024 1024 1024 --repeat 16
backends/heterogeneous/mrg run examples/mrg_gpu/multiplicar_matrices.mrg /tmp/c.u32 a.u32 b.u32 --shape 1024 1024 1024 --repeat 16
backends/heterogeneous/mrg run examples/mrg_gpu/reducir_suma.mrg /tmp/total.bin datos.u32
bash tests/heterogeneous_verify.sh
```

Para la suma se pasan dos vectores y para la reducción uno. El tamaño vectorial se infiere del archivo en `run` y se declara con `--length` en `plan`. El producto requiere `--shape M K N`. Las unidades del JSON son bytes y nanosegundos.

`--repeat` ejecuta de 1 a 64 solicitudes idénticas sobre las mismas entradas y publica el último resultado. Reutiliza el contexto y los buffers, y ejecuta las copias de entrada y salida en cada solicitud GPU. El valor inicial es 1. `--memory-mib` fija el presupuesto de buffers del trabajo GPU, incluido staging, con 256 MiB por defecto. `--cpu` en `run` ejecuta la referencia CPU para comparar.

La política usa las campañas de fase 10 del Ryzen 9 PRO 7940HS con la RTX 2000 Ada y la Radeon 780M. Comprueba el nombre del dispositivo y la versión exacta del controlador antes del despacho. Selecciona CPU en equipos sin calibración aplicable, ante falta de memoria autorizada o cuando el costo GPU es mayor. Si una GPU elegida falla, reintenta el cálculo en CPU y registra el fallo en el JSON. La ruta CPU requiere GCC. La GPU requiere también el compilador glslc, el cargador Vulkan y acceso al dispositivo.
