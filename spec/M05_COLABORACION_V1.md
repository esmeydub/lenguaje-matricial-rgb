# M05 v1 — Colaboración de productores de regiones

**Base.** Contratos de M02, publicación atómica de M03 y autoría directa en RGB de M04.  
**Aplicación.** Cotizador de despacho con dos regiones RGB888 compiladas con el perfil B016-A 2. Cada productor recibe una interfaz fija y escribe su propia región.

## Contratos y composición

Los puertos son U24 y se transfieren como tres bytes little-endian por valor. La ABI B016-A recibe dos puertos por stdin, devuelve uno por stdout y usa el estado 2 para errores aritméticos. El anfitrión verifica los rangos antes de invocar las regiones.

| Región | Entradas | Salida |
|---|---|---|
| Embalaje | Unidades de 0 a 16 777 215 y capacidad de caja de 1 a 65 535 | Cajas necesarias, redondeadas hacia arriba. |
| Tarifa | Cajas de 0 a 16 777 215 y centavos por caja de 0 a 65 535 | Costo de las cajas más 250 centavos por cada pallet iniciado de 40 cajas. |

La salida cajas de embalaje tiene el mismo tipo, nombre y rango que la primera entrada de tarifa. Se enlazan esos puertos por identidad. El usuario aporta los otros valores. El anfitrión da formato a la cotización. Las dos regiones ejecutan los cálculos nativamente. Una salida que excede U24 se rechaza como error aritmético y la interfaz entrega un error en lugar de una cotización parcial.

La autorización de invocación se verifica para ambas regiones antes de ejecutar la primera. El perfil mantiene la composición en el anfitrión a través de dos ELF B016-A verificados. El enlace integrado dentro de un solo binario corresponde a H4-E.

## Propuesta y autoridad

Una propuesta aporta un ID de región, versión base de la publicación, generación que espera sustituir, contrato y bytes de su fuente .mrg. El anfitrión asocia a la entrega el productor conocido. La identidad del productor se establece en el canal local de entrega. El catálogo de confianza asigna a cada agente el permiso de editar su propia región y reserva la publicación al integrador. Los permisos de edición, publicación e invocación se verifican por separado.

Toda propuesta debe conservar el contrato oficial, incluidos los efectos de la ABI. El registro publicado guarda el productor asignado, la nueva generación, el SHA-256 de la fuente y el SHA-256 del ELF. Los hashes identifican artefactos por contenido. La autenticación externa de productores y firmas queda fuera de este perfil local.

## Publicación y conflictos

- Cada lote se aplica a la versión vigente. Las propuestas de ambos productores pueden compartir la misma versión base y publicarse juntas si sus regiones son distintas.
- Se rechazan dos propuestas sobre la misma región en un lote, una versión base obsoleta, una generación incorrecta, una entrega idéntica a la ya instalada y cualquier edición fuera del permiso del productor.
- El anfitrión valida primero la identidad, el contrato y el alcance de todas las propuestas. Luego compila y verifica cada artefacto en un directorio temporal, ejecuta casos de conformidad y verifica el enlace completo.
- El único cambio del estado publicado es la sustitución de la instantánea después de aprobar el lote entero. Si una región falla las pruebas o la publicación queda incompleta, la instantánea anterior sigue disponible. La publicación en memoria se serializa mediante un bloqueo. Entre dos actualizaciones que compiten desde la misma versión, se publica la primera. La otra debe preparar la propuesta contra la versión nueva.

## Base de confianza del demostrador

El anfitrión asigna identidades, conserva las concesiones, fija los efectos y opera el compilador de confianza. Los procesos nativos se ejecutan con entorno vacío, directorio temporal, entrada fija de seis bytes y un tiempo máximo por invocación. La conformidad funcional medida corresponde al corpus de pruebas. La protección frente a código nativo arbitrario, la persistencia de las publicaciones y la auditoría distribuida requieren garantías adicionales.
