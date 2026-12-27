# M04 — Expresión estructurada

**Base.** M02 y M03.  
**Estado.** PASS para constructor, reparación, publicación localizada y control determinista regional/SSA. BLOCKED para comparación con inferencia real.  
**Puerta R2.** La evidencia local cubre la herramienta. La comparación de expresión bajo un mismo modelo real sigue pendiente para la puerta M2.

## Protocolo y resultados locales

Ejecutar bash tests/m04_verify.sh desde la raíz. El verificador valida manifiestos antes y después. Se comprobaron 22 rechazos puntuales, incluyendo JSON inválido, autoridad, tipos, referencias, firma y carrera por versión obsoleta. Se verificaron la forma canónica, el protocolo del adaptador y la publicación de una edición individual por M03.

El control empareja cinco tareas de aritmética, decisión, composición, reparación y permisos. Semilla del corpus 4016 y semillas 4016–4020 por par. Cada formato recibe el mismo presupuesto de dos propuestas y tope solicitado de 3072 tokens por propuesta. El emisor fixture-v1 produce fallos controlados de sintaxis, de tipos de llamada, de autoridad y de comportamiento. Los oráculos independientes contienen 112 vectores por perfil y comprueban valores, errores y orden de las lecturas. Los vectores no forman parte de la entrada entregada al generador. Los casos pasan también por una prueba de edición basada en M03.

| Métrica del control | Regional | SSA |
|---|---:|---:|
| Propuestas iniciales válidas | 2/5 | 2/5 |
| Propuestas iniciales funcionalmente correctas | 1/5 | 1/5 |
| Tareas aceptadas tras reparación o segunda propuesta | 5/5 | 5/5 |
| Propuestas totales | 8 | 8 |
| Reintentos del emisor | 3 | 3 |
| Operaciones de reparación local | 2 | 2 |
| Bytes totales propuestos, incluyendo reintentos | 5132 | 4395 |
| Bytes de artefactos aceptados en el perfil de entrada | 2904 | 2476 |
| Bytes tras normalizar a la forma regional canónica | 2904 | 2904 |
| Tiempo del adaptador, una corrida local del corpus | 3.50 ms | 3.76 ms |
| Tokens, tiempo de modelo y costo de inferencia | — | — |

La propuesta regional aceptada ocupó 17,3% más bytes que el control SSA. Ambas produjeron los mismos catálogos y artefactos regionales canónicos. La tasa de aceptación inicial del cuadro proviene de fallos inyectados y mide el recorrido de este control. El tiempo del adaptador incluye validación, reparación y pruebas funcionales. El tiempo y los bytes no se convierten a tokens.

## Comparación con modelo real

La consulta local a Ollama no encontró un servidor activo. Tampoco se encontró un modelo en los directorios de manifiestos consultados. El arnés acepta un proveedor local de confianza y registra por separado las métricas de inferencia que devuelva. Los campos ausentes quedan nulos. Los resultados del emisor determinista no sustituyen una comparación de modelos.

**Trazabilidad.** El constructor traduce propuestas exactas a los contratos regionales, conserva autoridad del anfitrión y entrega diagnósticos localizados. Los artefactos escritos por M04 pertenecen al laboratorio y la serialización nativa de .mrg corresponde a H4-E.
