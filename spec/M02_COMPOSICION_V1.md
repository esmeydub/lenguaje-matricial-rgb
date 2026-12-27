# M02 v1 — Contratos de composición regional

**Base.** M01 v1, B016-G, B016-H2 y B016-H4-C1.  
**Ámbito.** Perfil de laboratorio que valida y ejecuta composición sobre datos inmutables. La base estable conserva sus formatos y puntos de entrada.

## Identidad y selección

El catálogo tiene hasta 2048 regiones. Cada ID es una ruta de uno a cuatro segmentos ASCII con forma de identificador, de 1 a 32 caracteres por segmento. Los IDs son únicos. Toda región anidada tiene padre directo de tipo definición. Dos subregiones pueden compartir el último segmento si sus rutas son distintas. La resolución es exacta y el orden del catálogo carece de significado.

Una selección resuelve un hijo directo por ID de padre y nombre simple. Devuelve el ID del hijo. Funciona por igual con datos y definiciones. Falla si el padre es un dato, el nombre es inválido o el hijo falta. La selección, la pertenencia y las coordenadas de M01 carecen de autoridad. Un integrador espacial futuro debe resolver primero la región física a un ID de catálogo y luego validar su contrato.

## Interfaz de una definición

| Campo | Contrato v1 |
|---|---|
| Entradas y salidas | Vectores posicionales de hasta 16 puertos cada uno. Tipos U24 y Bool, con coincidencia exacta en llamadas y retornos. El vector puede estar vacío. |
| Efectos | Conjunto exacto de IDs de los datos inmutables leídos directa o transitivamente. Una lectura repetida sigue siendo observable en la traza. |
| Permisos | Conjunto exacto de pares (derecho, ID) necesarios. INVOKE se aplica a una definición concreta y READ a un dato concreto. Los derechos carecen de comodines y de herencia. |
| Presupuesto | Cota superior declarada de 0 a 1 000 000 unidades para una aplicación, incluidas sus llamadas transitivas. |
| Dependencias | Conjunto exacto de IDs consultados directamente por Read y Call. La clausura transitiva se deduce del grafo de llamadas. |

Un dato declara ID, tipo y valor. U24 abarca 0 a 16 777 215. Bool admite verdadero o falso y tiene tipo distinto de U24.

El cuerpo es una lista lineal con hasta 1024 instrucciones por definición y 16 384 para el catálogo completo. El conjunto de operaciones del laboratorio admite literales, suma U24 con detección de desbordamiento, comparación U24 que retorna Bool, lectura de un dato y llamada. Los operandos localizan un puerto de entrada o un puerto de resultado de una instrucción anterior. Cada salida se vincula a un puerto existente del tipo declarado. Los cuerpos producen sus resultados en orden de instrucción y cada llamada liga sus entradas a valores, ejecuta la definición compartida y devuelve sus puertos al llamador. La instancia mantiene argumentos, resultados y autoridad propios.

## Enlace, autoridad y recursos

1. Resolver el directorio y las dependencias por identidad antes de ejecutar. El grafo de llamadas debe ser acíclico, incluida la autorrecursión, y admite hasta 16 marcos activos. Las definiciones que comparten un callee conservan un solo cuerpo de ese callee.
2. Validar la firma de cada arista tras validar el destino. Cada arista Call declara un conjunto delegado exactamente igual a los permisos del callee. El llamador requiere INVOKE sobre el callee y todos los permisos delegados. Read requiere READ sobre su destino. Los efectos y permisos de cada definición deben coincidir con los derivados de su cuerpo y de las llamadas. Los permisos omitidos y los adicionales se rechazan.
3. Para aplicar una entrada, el anfitrión concede INVOKE sobre ella y sus permisos declarados. Cada marco recibe solo la autoridad de su contrato. Una llamada recibe únicamente el conjunto delegado en su sitio. El anfitrión y la construcción de las estructuras del laboratorio en Python forman parte de la base de confianza.
4. Una instrucción cuesta una unidad. Call cuesta una unidad más el trabajo de su cuerpo. La cota se calcula en orden topológico y cobra cada sitio de llamada, incluso si varios reutilizan la misma definición. El presupuesto declarado de cada definición debe cubrir esa cota. Cada aplicación recibe un contador de ejecución de 0 a 1 000 000 que comparten todos sus marcos. El costo se cobra antes de cada instrucción. Un cuerpo vacío puede devolver entradas con cero unidades. El contador mide pasos del modelo.
5. Un error de contrato devuelve un diagnóstico con código, ID y posición cuando aplica. Agotamiento y desbordamiento detienen la aplicación, conservan la traza de lecturas ya efectuadas y devuelven un código de error sin valores de salida. Una aplicación nueva tiene un contador y una traza propios.

## Ejemplo

La definición app tiene una subregión de datos seed y una definición hija step. Step tiene su propio dato bias. App lee seed, aplica step dos veces con entradas distintas, suma los dos resultados y compara la suma con un umbral. Su firma es (U24, U24) → (U24, Bool). Las dos instancias de step reutilizan el mismo cuerpo. La autoridad de app incluye READ(seed), INVOKE(step) y READ(bias). Cada arista hacia step delega solo READ(bias). El presupuesto exacto de app es 9 unidades.

Si se omite READ(bias) al delegar, se rechaza el enlace. Si el anfitrión concede READ(bias) y omite INVOKE(step), se rechaza la aplicación. Si step llama a app, se rechaza el ciclo. Con presupuesto de ejecución 8, la aplicación conserva sus lecturas ya realizadas y devuelve agotamiento.

## Frontera de integración

Este perfil ofrece un contrato inicial para la puerta M1 de R2. El oráculo compara un grafo plano independiente sobre valores, errores, contador y orden de lecturas. La instrumentación de tamaño compara referencias simbólicas e índices en dos representaciones JSON de laboratorio con reutilización convencional. La integración con la IR nativa y con el contenedor .mrg queda para H4-E. Escritura, transferencia de propiedad, efectos externos y validación incremental requieren sus propios contratos.
