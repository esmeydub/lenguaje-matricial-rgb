# Reducción vectorial MRG en Vulkan

**Base.** R2 fase 10 y §12, backend GPU de suma vectorial. **Leyes.** L04, L05, L13–L19 y R28.

Se incorpora MRGR0001 para distinguir la suma total de la suma elemento a elemento. Se valida la secuencia RGB antes de emitir el kernel GLSL/SPIR-V y el control C nativo. El total exacto tiene 64 bits porque el rango de la suma supera el de una entrada U24. La implementación Vulkan usa dos palabras y acarreo para mantener el contrato sin exigir enteros de 64 bits en el dispositivo.

Se reutilizan la selección de dispositivo Vulkan y las funciones de memoria, barreras, timestamps y cierre del backend vectorial. El código nuevo controla su propio despacho y la disposición de datos. Se limita a 2.048 grupos iniciales y usa un segundo despacho de un grupo para reducir sus parciales. Una barrera separa la escritura y lectura de los parciales. El cálculo de un grupo solo escribe la salida directamente. Se retiene un buffer temporal de parciales para usar el mismo layout.

La verificación enfrenta el shader y C optimizado a una referencia independiente. El conjunto incluye pruebas con acarreo, grupos completos e incompletos, distribución con paso, longitud máxima y estados inválidos. La campaña ejecuta entradas válidas dinámicas y alterna el orden de CPU y GPU. Se miden el tiempo de las copias del dispositivo y el total de pared hasta el escalar visible al host. La creación del pipeline, la reserva, la grabación inicial y la compilación se registran aparte.

Esta entrega cubre una reducción exacta por solicitud. Mantener un vector residente entre kernels y decidir automáticamente el destino pertenecen a la fase heterogénea del plan.
