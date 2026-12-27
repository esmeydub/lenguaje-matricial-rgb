# Matriz de compatibilidad

La validación de este corte se hizo en Linux x86-64, con Python 3.14.10, Rust y Cargo 1.99.0, GCC 15.3.0 y shaderc 2026.4. El proyecto se construyó desde el árbol fuente y Cargo usó el lockfile sin red. La matriz describe el entorno probado.

| Perfil | Entorno probado | Dependencias de la ruta | Evidencia |
|---|---|---|---|
| CPU MRGE0001 | AMD Ryzen 9 PRO 7940HS, Linux x86-64 | Python, Rust/Cargo, GNU `as`, `ld` y `objdump` | ELF auditado y ejecución de despacho mediante el SDK. |
| Datos en CPU | Linux x86-64, GCC 15.3.0 | Python y GCC | Suma, reducción y producto a través del selector, con retorno CPU en cargas pequeñas. |
| Vulkan discreta | RTX 2000 Ada, controlador NVIDIA 550.163.01 | Vulkan, GCC, glslc y un dispositivo con cola y marcas de tiempo de cómputo | Prueba del SDK para los tres perfiles. |
| Vulkan integrada | Radeon 780M, RADV Mesa 26.1.6-1 | Vulkan, GCC, glslc y un dispositivo con cola y marcas de tiempo de cómputo | Prueba del SDK para los tres perfiles. |
| Vulkan por software | Mesa llvmpipe 26.1.6, LLVM 21.1.8 | Vulkan, GCC, glslc y el ICD de software | Pruebas funcionales de los tres perfiles. La ruta por software se solicita explícitamente. |
| Selector F11 | Ryzen 7940HS, RTX 2000 Ada y Radeon 780M calibradas | Las de CPU. Vulkan al elegir GPU | Evidencia previa de detección, memoria y retorno a CPU. La detección depende de la huella exacta del dispositivo y su controlador. |
| Catálogos y autoría | Python 3.14.10, biblioteca estándar | Python | Catálogo fusionado, ejecución y constructor F13 mediante el SDK. |
| Interfaz y administración | GTK 3.24.52, X11/Xvfb y SQLite 3.54.1 | Python del sistema, PyGObject, GTK 3 y SQLite para pedidos | Navegación, teclado, registros, transacciones y reapertura. |

Windows, macOS, ARM, NPU, otras versiones del controlador y otros escritorios carecen de una certificación de este corte. El SDK funciona desde el árbol del proyecto. Vulkan utiliza los drivers instalados y requiere acceso al dispositivo para la ruta física. Las aplicaciones de escritorio requieren una pantalla. Las pruebas de ventana usan Xvfb.

Ejecutar las verificaciones disponibles:

```bash
bash tests/sdk_f18_verify.sh
bash tests/sdk_f18_verify.sh --backend software
bash tests/sdk_f18_verify.sh --backend discrete
bash tests/sdk_f18_verify.sh --backend integrated
bash tests/ui_f15_verify.sh
bash tests/admin_f16_verify.sh
```

[Resultados de fase 18](../../evidence/F18_ESTADO.md).
