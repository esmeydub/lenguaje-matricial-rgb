# Fase 12 — Catálogo de componentes MRG

El perfil `MRG-COMPONENTS-1` usa un sobre JSON UTF-8 de hasta 1 MiB. Representa una aplicación por módulos y se traduce al modelo regional M02. Cada módulo declara un nombre ASCII de un segmento, componentes, recursos, importaciones por alias y componentes exportados. Un ID regional enlazado empieza con el nombre del módulo. Se conservan las reglas de identidad de M02, incluidas las rutas de hasta cuatro segmentos y la existencia del padre directo.

Cada componente declara nombre relativo, entradas, salidas, presupuesto, instrucciones y puertos de resultado. Los tipos son `u24` y `bool`. Un puerto `[null, índice]` lee una entrada y `[paso, índice]` lee el resultado de un paso anterior. Los recursos inmutables declaran nombre relativo, tipo y valor.

| Instrucción | Operandos |
|---|---|
| `literal` | Tipo y valor. |
| `add`, `less` | Dos puertos U24. |
| `read` | Recurso del módulo actual. |
| `call` | Nombre relativo o `@alias` importado y lista de puertos. |

Los aliases de importación identifican exclusivamente componentes exportados de otro módulo. Un alias debe usarse. Los recursos internos pueden ser leídos mediante un componente exportado que declare el efecto. El enlace deriva los efectos y permisos transitivos y deja que M02 valide firmas, ciclos y presupuesto. La ejecución exige autorización del anfitrión para la entrada y para todos los permisos de la clausura. Declarar una importación no concede autoridad de ejecución.

Cada catálogo publicado vive en una instantánea de M03. Un cambio requiere la instantánea vigente, un token de generación del objetivo y permiso de edición exacto. Un recurso nuevo debe conservar el tipo. Para actualizar un componente se presenta un catálogo candidato validado. Solo se admite un reemplazo con el mismo directorio de módulos, exportaciones e importaciones y sin cambios en otros registros. M03 comprueba firmas, efectos, permisos y presupuesto, revalida dependientes y publica la instantánea bajo bloqueo. Los lectores conservan la versión que ya obtuvieron.

El perfil usa ejecución regional experimental en memoria. La serialización del catálogo es JSON y los subsistemas estables conservan sus propios formatos `.mrg`. Las publicaciones de este perfil viven durante el proceso. Los permisos los establece el anfitrión de confianza.
