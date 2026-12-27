# Fase 14 — Fusión verificada de componentes

El anfitrión asigna a cada autor una tarea de fase 13 y una región exacta. El lote se construye con entregas identificadas por el anfitrión. El cuerpo generado solo contiene una propuesta estructurada de componente. La identidad del autor y los permisos provienen de la política local, fuera del cuerpo recibido.

Cada entrega lleva la versión base, el token del objetivo y los tokens de su clausura transitiva de dependencias. Un token contiene un ID regional y su generación. La fusión exige el conjunto exacto de tokens en orden canónico, una versión base vigente y objetivos distintos. Cualquier entrega sobre una versión anterior debe prepararse de nuevo. Dos objetivos distintos pueden depender entre sí dentro de un lote cuando ambos se propusieron contra la misma instantánea.

El anfitrión valida cada propuesta por separado con el constructor de fase 13. Incorpora únicamente los cuerpos aprobados a una copia del catálogo. Vuelve a enlazar el conjunto y comprueba que cada región conservó su contrato y que las regiones ajenas al lote permanecen iguales. La puerta funcional comprueba la composición antes de publicar. Un rechazo deja la instantánea previa disponible.

Un publicador autorizado activa todo el lote de una vez bajo bloqueo. La versión avanza en uno y cada objetivo cambia de generación una vez. Las lecturas que conservan la instantánea anterior pueden seguir usándola. Las entregas registran autor, región, generación y SHA-256 de la propuesta y del componente final. El recibo identifica al publicador y el hash del catálogo.

Este perfil usa la ejecución regional de fase 12 y la autoría estructurada de fase 13. La autenticación de actores es local al anfitrión. El recibo SHA-256 documenta la procedencia local y no equivale a una firma. La publicación transaccional vive en memoria. El catálogo y el recibo persistidos son artefactos reproducibles del demostrador.
