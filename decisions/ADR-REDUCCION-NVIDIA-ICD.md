# Aislamiento del controlador NVIDIA para reducción MRGR

**Base.** MRGR0001, backend Vulkan de reducción y evidencia de publicación F18.

El ejecutor de reducción instrumentado en una copia temporal mostró esperas en `vkCreateDevice`. El fallo precedió a la reserva y al despacho del kernel. El control con detección normal también devolvió dispositivo perdido. El ICD NVIDIA aislado completó el corpus alternado de comparación. Desactivar la capa implícita Mesa de selección también completó el corpus. Quitar solo Nouveau mantuvo un fallo. Las pruebas delimitan el problema a la inicialización bajo ese contexto de descubrimiento. La causa interna del controlador o de una capa queda abierta.

La corrección vive en una entrada aditiva. Confirma un dispositivo NVIDIA real mediante las propiedades Vulkan, y aísla el manifiesto correspondiente para la invocación del ejecutor MRGR existente. El anfitrión acota la espera, termina el grupo de procesos propio al agotarse el plazo y publica el resultado solamente después de un éxito. El kernel y su formato se reutilizan desde los bloques versionados.
