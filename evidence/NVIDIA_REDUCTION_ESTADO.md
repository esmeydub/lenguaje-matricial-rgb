# Reducción NVIDIA con descubrimiento automático

**PASS local en la NVIDIA RTX 2000 Ada, controlador 550.163.01.** La ruta [reduction_auto](../backends/gpu/reduction_auto/README.md) cumple el ABI de MRGR0001 sin requerir una variable de selección de controlador en el entorno del usuario. El ejecutor de reducción, el SDK estable y la versión publicada conservan sus bytes.

## Diagnóstico

El ejecutor instrumentado en una copia temporal se detuvo dentro de `vkCreateDevice`. También devolvió `VK_ERROR_DEVICE_LOST` desde esa llamada. El bloqueo observado precedió al envío del kernel, al fence y a la consulta de timestamps. La campaña alternada usó el mismo ejecutor, shader y vector 10, 20, 30 en las cuatro modalidades.

| Control | Ejecuciones | Fallos |
|---|---:|---:|
| Descubrimiento predeterminado | 24 | 3 |
| Manifiesto NVIDIA aislado | 24 | 0 |
| Solo Nouveau desactivado | 24 | 1 |
| Selector implícito Mesa desactivado | 24 | 0 |

En la detección predeterminada se observaron dos tiempos agotados antes de retornar de `vkCreateDevice` y una devolución de dispositivo perdido. Con Nouveau desactivado se observó una devolución de dispositivo perdido. Los resultados son compatibles con una interacción durante la inicialización con varias rutas de descubrimiento o una capa implícita. Las observaciones identifican la llamada bloqueada y un aislamiento reproducible. No identifican qué función interna del controlador causó el fallo. [Trazas resumidas](NVIDIA_REDUCTION_DIAGNOSTICO.json).

## Corrección y evidencia

Una sonda acotada comprueba la clase discreta, el fabricante NVIDIA y el controlador propietario usando Vulkan. El anfitrión restringe el manifiesto de ICD solo en su proceso hijo y ejecuta el perfil MRGR estable. Las preferencias explícitas del usuario conservan prioridad. La publicación de datos utiliza un temporal, y los timeouts del hijo quedan acotados.

Pasaron 24 solicitudes en NVIDIA, con detección del sistema libre de overrides Vulkan, modos automático y discreto, entradas vacías, fronteras de grupo, una entrada de 65.537 palabras y valores inválidos. El corpus de 12 tamaños de reducción pasó en la GPU NVIDIA. Pasaron siete solicitudes en Vulkan por software, las pruebas de fallback, plazo y exclusividad, y la regresión del backend estable. Se comprobaron los hashes de los 687 archivos preexistentes.

```bash
bash tests/nvidia_reduction_auto_verify.sh --device nvidia --count 24
bash tests/nvidia_reduction_auto_verify.sh --device software
backends/gpu/reduction_auto/mrg verify examples/mrg_gpu/reducir_suma.mrg
```

[Decisión técnica](../decisions/ADR-REDUCCION-NVIDIA-ICD.md) · [Manifiesto](NVIDIA_REDUCTION_MANIFEST.sha256).
