# Demostrador GTK con escenas RGB

**Base.** Fase 15 de R2, componentes F12 y catálogo fusionado F14. **Leyes.** L01, L04, L09–L11, L13–L19.

Se usa GTK 3 para abrir una ventana de escritorio sin un servicio web. El archivo de aplicación reúne una matriz RGB de escenas, textos y el catálogo que contiene las reglas de cotización. El anfitrión traduce las instrucciones visuales a widgets y conecta el evento de envío con el ejecutor regional. Los widgets y los cuadros se reutilizan por función dentro del perfil.

El estado de presentación vive en una sesión de memoria. Los datos inválidos se señalan en el formulario y no se agregan a la tabla. El gráfico usa los totales de las filas y el texto muestra los valores exactos. Los botones ofrecen navegación por teclado y las entradas pueden enviarse con Enter. La prueba ejercita los eventos sobre una ventana real GTK en Xvfb.

La gramática inicial cubre el cotizador. La ejecución del cálculo sigue en F12 y la interfaz requiere el anfitrión GTK y sus dependencias. No hay servidor ni persistencia en esta entrega. La fase 16 amplía el alcance de sistemas administrativos.
