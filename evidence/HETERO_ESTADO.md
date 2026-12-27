# Fase 11 — Despacho automático CPU/GPU

**PASS local.** La ruta [backends/heterogeneous/mrg](../backends/heterogeneous/mrg) usa la fuente MRG para compilar y ejecutar suma vectorial, reducción o producto de matrices. La política consulta el costo por tamaño y forma, las dos direcciones de copia, la preparación inicial y el presupuesto de memoria. El diseño está en [ADR de fase 11](../decisions/ADR-HETEROGENEO-F11.md) y el contrato en [HETEROGENEO_F11](../spec/HETEROGENEO_F11.md).

## Cargas y punto de decisión

La política conserva CPU para los casos de suma y reducción del corpus, donde las campañas de fase 10 favorecieron CPU tras incluir las transferencias. En producto cuadrado de lado 1.024, estima CPU para una solicitud fría. Con ambas GPU calibradas visibles, cambia a la RTX a partir de 14 solicitudes iguales con la preparación compartida y el margen del 20 %. Con lado 768, el cambio estimado es a partir de 46 solicitudes. Estos puntos corresponden al modelo local y a la política de margen. La campaña ejecutó una solicitud fría y un lote de 16 a lado 1.024.

En cada solicitud del lote se subieron 8 MiB y se bajaron 4 MiB. Las cifras de abajo son observaciones de una campaña de integración por dispositivo, en CPU lógica 0. Los tiempos de pared incluyen compilación, detección, preparación, ejecución y la publicación final. Los percentiles que alimentan la estimación proceden de fase 10.

| Dispositivo disponible | Una solicitud automática | 16 en automático | 16 forzadas a CPU | Mejora de pared del lote |
|---|---:|---:|---:|---:|
| RTX 2000 Ada con ambas GPU visibles | 0.203 s, CPU | 0.837 s, GPU | 1.226 s | 1.46× |
| Radeon 780M con ICD RADV | 0.197 s, CPU | 0.684 s, GPU | 1.202 s | 1.76× |

- RTX 2000 Ada con ambas GPU visibles. Detección 225.51 ms, construcción 391.46 ms, preparación de GPU 91.80 ms y solicitudes 89.14 ms. [Mediciones](HETERO_DISCRETE.json).
- Radeon 780M con ICD RADV. Detección 114.19 ms, construcción 379.24 ms, preparación de GPU 15.70 ms y solicitudes 155.27 ms. [Mediciones](HETERO_INTEGRATED.json).

En ambas campañas, el límite de 1 MiB mantuvo CPU. Un fallo controlado del compilador de shaders también volvió a CPU. El SHA-256 de la matriz final coincidió entre la solicitud individual, el lote GPU, el lote CPU y los dos casos de recuperación. La suite incluye CPU sin calibración, driver distinto, ausencia de GPU, forma rectangular, cambio de volumen de transferencias a igual número de operaciones, vector vacío, rangos inválidos y rechazo de sobrescritura.

Los resultados de las dos GPU se obtuvieron bajo distinta visibilidad del cargador Vulkan. La campaña Radeon aisló RADV para validar la elección integrada. Los totales del comando incluyen la detección y el arranque observados en cada campaña. La serie mide solicitudes repetidas sobre los mismos datos, volviendo a RAM entre ellas. Una ejecución GPU cálida con datos residentes pertenece a otro contrato.

## Reproducción y regresión

```bash
bash tests/heterogeneous_verify.sh
taskset -c 0 bash tests/heterogeneous_verify.sh --target discrete --record /tmp/hetero-rtx.json
VK_DRIVER_FILES=/usr/share/vulkan/icd.d/radeon_icd.json taskset -c 0 bash tests/heterogeneous_verify.sh --target integrated --record /tmp/hetero-radeon.json
bash tests/gpu_vector_verify.sh
bash tests/gpu_reduction_verify.sh
bash tests/gpu_matmul_verify.sh
bash tests/cpu_canonical_verify.sh
bash tests/verify.sh
```

Pasaron las regresiones de los tres perfiles GPU y de CPU canónico. Se comprobaron los hashes de los 554 archivos preexistentes. El [manifiesto](HETERO_MANIFEST.sha256) enumera los archivos nuevos.
