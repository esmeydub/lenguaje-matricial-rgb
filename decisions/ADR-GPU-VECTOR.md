# Primer backend GPU — suma de vectores RGB

**Base.** Plan R2 §0.7, §4.5, fase 10 y §12, posterior a la consolidación CPU. **Leyes aplicadas.** L04, L05, L13–L19 y R28.

Se adopta un perfil experimental independiente, MRGV0001, con una matriz de cuatro instrucciones para expresar lectura, suma comprobada U24 y escritura. Vulkan/SPIR-V es el destino de compilación y C vectorizable es la referencia de CPU. Ambos se generan del IR validado. La comprobación diferencial calcula cada posición con una referencia de 64 bits independiente del shader y del C generado. El perfil permite probar la primera operación de datos paralelos con entradas dinámicas y una fuente RGB pequeña que puede escribir o modificar una IA.

El host reserva dos buffers de entrada y uno de salida en memoria accesible al dispositivo. Reserva staging separado, con memoria de host coherente y preferencia por memoria cacheada para leer la salida. Cada ejecución tiene copias explícitas, barreras de visibilidad y un fence. La publicación del resultado espera la terminación y comprueba los valores. El driver y el runtime Vulkan forman parte de la base de confianza.

La elección de dispositivo es explícita por clase. El perfil rechaza tamaños fuera del contrato y requiere timestamps para separar los intervalos. El ejecutor en software sirve para pruebas funcionales y permanece etiquetado como software. El control CPU usa el mismo formato de entrada y salida y mide una sola CPU lógica con compilación nativa optimizada. Las mediciones Vulkan incluyen staging y salida accesible desde el host. Las mediciones del kernel corresponden al intervalo entre las marcas de transferencia y cálculo e incluyen la sincronización del tramo. Se registra aparte la preparación de buffers, comandos y pipeline.

El alcance es la suma vectorial y su comparación con CPU. La reducción y la selección automática CPU/GPU corresponden a experimentos posteriores del plan.
