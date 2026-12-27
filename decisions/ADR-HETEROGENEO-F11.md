# Despacho heterogéneo en el host

**Base.** Fase 11 del plan R2, GPU-VECTOR, GPU-REDUCTION, GPU-MATMUL y CPU canónico. **Leyes.** L04, L05, L13–L19, R28.

La fase se integra en `backends/heterogeneous/mrg`. Comparte el frontend y las implementaciones de los perfiles GPU. Un ejecutor nuevo usa el C optimizado al elegir CPU y usa los jobs Vulkan ya verificados al elegir GPU. Elige por carga y por lote de solicitudes de la misma geometría. La política se mantiene separada del compilador, de la preparación de archivos y del despacho nativo.

La planificación lee las mediciones de fase 10 protegidas por los manifiestos del proyecto. Compara CPU y GPU con entradas y salidas en RAM, y utiliza las mediciones de las transferencias de fase 10. La huella del dispositivo incluye clase, nombre y driver. Solo se consulta Vulkan si una predicción GPU vence con margen y cabe en el presupuesto. El costo esperado incluye una reserva inicial para esta detección. La verificación de GPU repite la huella al abrir el contexto. Los errores de la ruta GPU pueden volver a CPU sobre las mismas entradas temporales.

El primer comando parametriza el número de ejecuciones que compartirán preparación. Los valores vuelven al host en cada ejecución, incluso dentro del mismo lote. Los datos y resultados conservan el ABI de cada perfil. La evidencia distingue predicción, tiempo de construcción y de preparación, copias, kernel, recorrido de solicitudes y total del comando.
