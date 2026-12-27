# M01 v1 — Semántica espacial experimental

**Base** B007, B008, B011 y B016-H4-C1. **Puerta R2** M01. **Ámbito** corpus comparativo de relaciones entre código y datos.

## Los tres perfiles

Los perfiles representan el mismo grafo tipado. Cada región tiene un identificador estable, un tipo y una secuencia RGB888. Cada región de código tiene un operando de datos y una dependencia opcional sobre el resultado de otra región de código. Los perfiles comparten las mismas reglas de tipos, identidad y evaluación.

| Perfil | Ubicación | Operando de datos |
|---|---|---|
| 0, lineal | Secuencias RGB consecutivas por ID | ID de datos explícito |
| 1, espacial explícito | Rectángulo en una matriz | ID de datos explícito |
| 2, espacial geométrico | Rectángulo en una matriz | Región de datos cuyo origen coincide con el extremo derecho del rectángulo, en la misma fila |

Solo el perfil 2 usa X/Y para determinar una arista semántica. La dependencia código→código usa identidad estable en los tres perfiles. La relación espacial identifica un operando de datos y carece de efectos sobre permisos.

## Formato M01 v1

Todos los enteros multibyte se almacenan en orden de bytes alto a bajo. El encabezado de 12 bytes contiene la etiqueta de versión de cuatro bytes M01 y NUL, el perfil u8, un byte reservado en cero, ancho y alto u16, y número de regiones u16 entre 1 y 256. El perfil lineal usa dimensiones 0×0. Los perfiles espaciales aceptan de 1 a 512 en cada eje.

El directorio contiene un registro por región en orden estrictamente creciente de ID. Cada registro comienza con ID u16 distinto de cero, tipo u8 (1 código, 2 datos), flags u8 en cero y dependencia u16. El valor cero indica ausencia de dependencia. En los perfiles espaciales siguen X e Y u16. Luego, únicamente para registros de código en los perfiles 0 y 1, se escribe el ID u16 del dato. El tipo determina el tamaño del registro y del contenido. Las regiones de datos tienen dependencia cero.

Al terminar el directorio empieza el contenido RGB, tres bytes por píxel. El perfil 0 concatena el contenido exacto de cada región en el orden del directorio. Los otros perfiles almacenan el raster completo en orden de filas. La longitud de contenido debe coincidir exactamente con el tamaño esperado. Los códigos y valores usan un subconjunto de la codificación C2 de B007: el código tiene tres píxeles, (1,a,0), (1,b,0), (2,2,1), y expresa la suma de dos constantes. La región de datos tiene un píxel cuyo valor es U24. La regla del laboratorio suma al resultado C2 el dato enlazado y, si existe, el resultado de la dependencia. Se rechaza una suma fuera de U24. Cada dependencia debe señalar código de ID menor. El orden por ID define el orden de evaluación.

## Coordenadas y relocalización

El origen de la matriz es la esquina superior izquierda. X aumenta hacia la derecha, Y hacia abajo. El rectángulo es semiabierto y tiene altura 1. Código tiene ancho 3 y datos ancho 1. Se rechazan coordenadas fuera de límites y cualquier solapamiento. El anidamiento se limita al raster raíz con regiones hijas planas. Los huecos son píxeles RGB cero y se incluyen en los bytes del artefacto. En el perfil geométrico, la arista existe únicamente si se encuentra una región de datos cuyo origen es exactamente (X+3,Y). La unicidad de ese origen se deriva del rechazo de solapamiento.

Una relocalización espacial especifica desplazamientos por ID y produce un artefacto nuevo solo si valida y conserva el grafo normalizado, incluidas las identidades de ambas aristas, operandos y resultados. Mantiene el original ante un rechazo. En el perfil explícito se puede mover una región de código sola. En el geométrico, la pareja código/dato debe permanecer adyacente bajo la regla anterior. Una dependencia cruzada por ID sobrevive al traslado. Si un intercambio de posiciones conserva una matriz válida pero cambia los IDs enlazados, se rechaza como relocalización.

### Ejemplos

- Válido en una matriz 8×2. Código 1 en (0,0) se enlaza con datos 2 en (3,0). Código 3 en (4,0) se enlaza con datos 4 en (7,0) y depende de código 1. Mover las regiones 1 y 2 juntas a la fila 1 preserva las relaciones.
- Inválido para el perfil geométrico. Mover solo código 1 a la fila 1 deja el dato fuera de la posición exigida.
- Inválido en ambos perfiles espaciales. Colocar datos 2 en (2,0) solapa el rectángulo de código 1.
- Válido como matriz nueva, inválido como relocalización geométrica. Intercambiar los dos datos crea dos relaciones de adyacencia válidas con identidades distintas.

El formato se usa solo en el laboratorio de M01. Las interfaces de composición, autoridad y presupuestos por región corresponden a M02.
