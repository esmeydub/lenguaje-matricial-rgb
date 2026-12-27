# MRGADM01 — Administración de pedidos

El perfil de fase 16 empaqueta la interfaz MRGUI001, un catálogo F12 con las reglas administrativas y los rótulos de la pantalla Pedidos. La cabecera es `MRGADM01` ASCII y tres longitudes u32 LE para esas secciones. El archivo termina con un CRC32 u32 LE sobre las secciones y la cabecera. El anfitrión valida la geometría interna de la interfaz, el catálogo, los límites de tamaño y los rótulos antes de abrir la ventana.

Los pedidos contienen cliente, dos importes U24 en centavos, el total calculado por MRG, estado, generación y fecha UTC. Los roles de las reglas MRG son calcular la cotización y evaluar el avance y la cancelación. La aplicación valida que el resultado respete el ciclo permitido:

- Pendiente avanza a Confirmado.
- Confirmado avanza a Completado.
- Pendiente y Confirmado admiten cancelación.
- Completado y Cancelado son terminales.

La persistencia vive en SQLite, en un archivo local elegido por quien ejecuta la aplicación. Crear un pedido o cambiar su estado agrega un movimiento en la misma transacción. Una transición exige la generación vigente. El filtro admite estados enumerados y la tabla consulta hasta 50 entradas por página mediante un cursor de ID. El resumen cuenta todos los pedidos por estado y suma el total de los completados.

Los datos de cliente se validan como texto y se pasan por parámetros al motor SQLite. Las bases nuevas se crean con permisos de archivo 0600. El ejecutor comprueba el identificador y la versión de la base. El alcance es un operador local con acceso al archivo, sin roles remotos ni autenticación de servidor. Los componentes regionales se ejecutan con el anfitrión F12 y la ventana usa GTK 3.
