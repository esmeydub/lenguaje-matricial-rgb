# Administración local con reglas MRG y SQLite

**Base.** R2 fase 16, ventana F15 y catálogo de cotización F14. **Leyes.** L04, L09–L11, L13–L19.

Se reutiliza la ventana GTK y la vista de cotización de F15, añadiendo Pedidos. El anfitrión conecta los campos, eventos, tabla, filtros y resumen con un servicio transaccional. MRG conserva el cálculo de importes y aporta dos componentes de transición. Separar reglas, GTK y almacenamiento permite probar la aplicación contra una referencia de estados sin abrir una ventana.

SQLite aporta un registro persistente de pedidos y sus movimientos para el mismo operador local. Los parámetros evitan interpretar datos del cliente como SQL. La transacción adquiere el permiso de escritura al inicio, comprueba la generación y agrupa la actualización con su movimiento. La base guarda su identificador y versión. Las pruebas cubren rollback y dos escrituras competidoras.

El archivo de aplicación incorpora pantalla y reglas conforme a MRGADM01. La base de trabajo queda fuera para conservar estados al cerrar. Los tamaños registrados distinguen archivo de aplicación, base generada y dependencias del anfitrión. Las comprobaciones de teclado y nombres accesibles cubren los controles probados en GTK.
