# B002 — Estudio preliminar de hardware

Estado: hipótesis técnicas y captura local; fase 01 abierta. No constituye validación de un backend.

## CPU x86-64
La ISA opera sobre registros, memoria e instrucciones codificadas en bytes. La matriz es fuente, no una instrucción física. Linux usa ELF para ejecutables y ABI System V AMD64 para llamadas de funciones; las llamadas al kernel tienen una convención distinta. El backend deberá respetar alineación, registros preservados, relocaciones y permisos de páginas. CPUID y el estado habilitado por el SO condicionan SIMD; no asumir AVX por el nombre comercial. Comparar escalar y SIMD, medir localidad y costo de decodificación.

## NVIDIA Ada
PTX es una ISA virtual; SASS es código máquina específico de GPU. La ruta soportada puede producir cubin mediante ptxas o compilar PTX mediante el controlador. CUDA, compilador y controlador no son equivalentes. La ejecución requiere contexto, buffers, lanzamiento y sincronización; medir transferencias y kernel por separado. No prometer emisión directa de SASS sin estudiar carga y documentación.

## AMD Radeon integrada
Identificar arquitectura real mediante herramientas locales; no deducir el objetivo LLVM únicamente del nombre comercial. AMDGPU dispone de objetivos ISA específicos y formatos de objetos de código. Vulkan/SPIR-V es una ruta intermedia portable, no ISA física. Memoria físicamente compartida no implica coherencia automática ni ausencia de sincronización. ROCm y soporte de la iGPU requieren comprobación específica.

## Contrato común
Tipos, efectos, propiedad y límites preceden a la selección de backend. La matriz no se envía como código ejecutable a la GPU. Evaluar RGB empaquetado de 3 bytes frente a representaciones internas alineadas de 4 bytes sin cambiar fuente canónica. No eliminar comprobaciones sin prueba. Medir CPU, GPU, transferencia, memoria y equivalencia de resultados. No fijar opcodes.

## Referencias técnicas para revisión posterior
- AMD64 Architecture Programmer’s Manual: https://www.amd.com/en/search/documentation/hub.html
- System V AMD64 ABI: https://gitlab.com/x86-psABIs/x86-64-ABI
- NVIDIA PTX ISA: https://docs.nvidia.com/cuda/parallel-thread-execution/
- LLVM AMDGPU usage: https://llvm.org/docs/AMDGPUUsage.html
- Vulkan specification: https://registry.khronos.org/vulkan/
Estas referencias se enumeran para investigación posterior; no se consultaron en línea durante este bloque.
