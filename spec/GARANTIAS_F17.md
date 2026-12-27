# Fase 17 — Garantías comprobadas de MRG

Las afirmaciones se limitan a los perfiles y puntos de entrada auditados. Se evaluaron los archivos locales, los validadores y el comportamiento sobre el corpus de fase 17 y las regresiones de cada bloque.

## CPU integrado

La ruta canónica captura una fuente regular y acotada, produce un candidato, analiza el ELF y contrasta efectos observables antes de publicar esos mismos bytes sin sobrescribir el destino. La comprobación estructural exige un segmento de carga RX, pila GNU RW, cobertura de las instrucciones y destinos coherentes. Para el subconjunto auditado de H4-E, el validador también comprueba formas de acceso local, inicialización y cotas acumuladas de pila, memoria de regiones y profundidad. La variante de lectura invariante añade verificación por pares para las instrucciones reemplazadas y la continuidad del resto del ELF.

La comparación semántica usa vectores finitos. El candidato se ejecuta con entrada explícita, directorio temporal, entorno vacío y tiempo límite por caso, bajo la autoridad del proceso local. El perfil presupone herramientas de compilación confiables. [Ruta canónica](../backends/cpu/mrg), [auditor H4-E](../benchmarks/h4e/verify_code.py), [comparación y publicación](../benchmarks/h4e/verify.py), [auditor de la optimización](../benchmarks/h5_loop/audit.py).

### Equivalencia de la lectura invariante

Para un ciclo elegible de N vueltas, con N ≥ 2, cada vuelta lee el mismo recurso mediante el mismo índice y carece de efectos sobre la memoria. Las tres primeras unidades se cobran antes de la primera comprobación de límites. Con combustible menor que tres se produce agotamiento. Con suficiente combustible y un índice inválido se produce error de límites. En el resto de los casos, sustituir las N lecturas por una conserva el valor y cobra otras `1 + 4 × (N − 1)` unidades. Si se completa el ciclo, ambos consumen `4 × N` unidades. En una ruta de error el valor parcial y el combustible restante quedan fuera del resultado del perfil.

El modelo ejecutable comprobó todos los presupuestos del tramo para N entre 2 y 64, fronteras de N igual a 4.096 e índices válidos e inválidos. El modelo comprueba estados, precedencia y combustible observable. Se apoya en las condiciones de elegibilidad y en que ninguna vuelta modifica la región. [Modelo](../benchmarks/f17/invariants.py), [emisor](../backends/cpu/examples/b016h5_loop_impl/emit.rs).

## Autoría, permisos y publicación

El constructor traduce un subconjunto de propuestas JSON o del AST textual a operaciones F12. El texto de la propuesta se analiza como datos. En F14, la identidad la asigna el anfitrión, cada autor tiene un objetivo exacto y la admisión verifica versión, generaciones y dependencias. Se valida el lote entero antes de publicar bajo bloqueo. Los tests de conflicto y fracaso de validación comprueban que el puntero publicado conserva la versión anterior.

Las garantías abarcan las operaciones de la API local. Los hashes sirven como evidencia de integridad y procedencia dentro del flujo de confianza. Los archivos persistidos requieren su propia autenticación si se cruzan fronteras de confianza. [Constructor](../engine/component_authoring/authoring.py), [fusión](../engine/component_collaboration/workspace.py).

## GPU

Los perfiles acotan geometría, operandos, tipos y lotes. Sus plantillas guardan los índices y las formas parciales. La campaña repasó suma, reducción y producto en Vulkan por software. La ruta depende del compilador SPIR-V, el cargador y el controlador Vulkan. No se verificó independientemente el SPIR-V arbitrario ni la implementación del driver.

El selector estima memoria y compara el tamaño real después de reservar buffers, antes del envío. Su presupuesto es una condición de despacho. No acota por sí mismo el pico durante la preparación ni la memoria privada del controlador. [Selector](../backends/heterogeneous/policy.py), [asignación y comprobación](../backends/heterogeneous/runner.c).

## Aplicación administrativa

La API abre una transacción de escritura inmediata, valida la generación y escribe el estado y el movimiento juntos. Los parámetros SQL preservan el texto del cliente. Los estados terminales se comprueban en el servicio. El modelo finito exploró las secuencias de cuatro intentos con avance, cancelación o generación obsoleta y confrontó cada paso con SQLite real. A cada prefijo procesado, la generación coincide con las transiciones publicadas. El estado coincide con el último movimiento. Un rechazo conserva ambos.

El contrato supone que el operador controla el archivo SQLite local y usa la API para escribir. El modelo no cubre modificación del archivo por terceros, caída del SO en cualquier punto ni autenticación de usuarios. [Transacción](../engine/admin_f16/store.py), [servicio](../engine/admin_f16/service.py).
