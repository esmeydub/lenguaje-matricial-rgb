# Producto de matrices MRG en Vulkan

**Base.** R2 fase 10 y §12, suma vectorial y reducción GPU aprobadas. **Leyes.** L04, L05, L13–L19 y R28.

MRGM0001 expresa el producto entero denso con dos lecturas y una salida. Los valores U8 y el límite de K garantizan que el resultado U32 sea exacto para toda entrada válida. El decodificador acepta una geometría RGB canónica y valida las operaciones y sus bindings antes de generar GLSL/SPIR-V y el control CPU en C.

El emisor Vulkan usa bloques con memoria compartida y conserva el contrato rectangular. La referencia CPU usa multiplicación por bloques con un bucle contiguo sobre columnas, compilado con GCC `-O3 -march=native`. Las pruebas comparan la matriz completa entre CPU y GPU. Una referencia escalar comprueba todas las celdas en matrices pequeñas y celdas de borde y seleccionadas con semilla en matrices grandes.

La ruta reutiliza el contexto Vulkan, selección de dispositivo, asignador y sincronización del backend de suma vectorial. Se miden subida de ambas entradas, cálculo, descarga de toda la matriz y recorrido completo desde los datos en RAM hasta el resultado en RAM. La campaña usa entradas U8 ya materializadas. La compilación, la validación del archivo de entrada y la preparación inicial quedan fuera del tiempo por solicitud. El perfil define un primer kernel entero y una medición reproducible. Sus cifras dependen de este tipo de datos, de la implementación CPU y de las formas del corpus.
