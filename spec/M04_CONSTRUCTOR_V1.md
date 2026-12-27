# M04 v1 — Constructor estructurado para IA

**Base.** Contratos de M02 y publicación transaccional de M03.  
**Ámbito.** Entrada estructurada de laboratorio para construir catálogos y proponer una edición localizada. El punto de entrada es `m04.cli`.

## Propuesta y control SSA

Ambos perfiles usan un objeto JSON con `profile`, `entry` y `regions`. La entrada y cada región se identifican con una ruta M02 escrita con separadores barra. Cada dato declara tipo y valor. Las definiciones declaran contrato, pasos y puertos de salida. Cada contrato lleva entradas, salidas, lecturas, permisos, presupuesto y dependencias. Se usan las instrucciones M02 literal, add, less, read y call.

| Perfil | Representación de un puerto | Identidad de paso |
|---|---|---|
| `m04-region-v1` | `{"arg":0}` o `{"node":"sum","out":0}` | ID local por cada paso. |
| `m04-ssa-v1` | `[null,0]` o `[2,0]` | Índice numérico en la secuencia SSA. |

El anfitrión puede entregar el esquema JSON del perfil al generador. Independientemente de esa restricción, el constructor verifica el contenido recibido. Los límites de lectura son 65 536 bytes UTF-8 y profundidad JSON 16. Se rechazan claves repetidas, campos fuera del esquema, listas fuera de límite, miembros duplicados de conjuntos y referencias a pasos futuros, inexistentes o fuera de rango. El plan M02 valida tipos, firmas, efectos, autoridad, orden de dependencias y presupuestos. El constructor rechaza un artefacto que supere el límite de bytes en su forma regional canónica.

El control es una IR SSA convencional de ranuras numéricas transportada en JSON, con los mismos contratos y operaciones. Permite variar el mecanismo de referencia y conservar las comprobaciones posteriores. La comparación cubre estos dos perfiles del laboratorio.

## Política, diagnóstico y serialización

El anfitrión fija un catálogo permitido y un techo de permisos por ID antes de recibir una propuesta. El documento generado declara sus contratos dentro de ese techo. La política es independiente del documento y se valida antes de construir el plan. La ejecución requiere todavía los permisos de entrada del anfitrión que exige M02.

Un diagnóstico estructurado incluye etapa, código, región, paso y campo según corresponda. Si un paso regional llegó con ID simbólico, se conserva ese ID en el diagnóstico. El resultado válido se serializa en UTF-8 con claves y conjuntos ordenados, directorio ordenado por ID y pasos en su orden de ejecución. Las referencias locales se normalizan a IDs n0, n1 y sucesivos. Los IDs de región y el orden de los puertos conservan su significado. Ambos perfiles producen el mismo artefacto canónico cuando construyen el mismo catálogo M02.

## Reparación y publicación

La reparación automática solo retira un cerco Markdown de un único bloque JSON o completa el puerto cero de un resultado cuando el productor declarado tiene exactamente una salida. Vuelve a pasar la validación íntegra tras aplicar esas operaciones. Los errores de autoridad, tipos o comportamiento pasan al generador como diagnósticos para una nueva propuesta. La reparación no modifica firmas, referencias de destino, valores, permisos ni efectos.

Para una edición existente, M04 comprueba que el catálogo completo propuesto cambia únicamente la región pretendida. Publica por medio de M03, con la versión y tokens de la instantánea que se editó. El almacén verifica autorización, contrato estable y obsolescencia antes de publicar. La tarea comparativa de permisos construye una variante de menor autoridad como artefacto nuevo. Las pruebas de edición cubren el rechazo de ese tipo de cambio sobre un contrato ya publicado.

## Uso directo

Emitir el esquema desde la raíz:

```bash
PYTHONPATH=benchmarks python3 -B -m m04.cli schema --profile m04-region-v1
```

Construir una propuesta desde stdin. El archivo de política aportado por el anfitrión es un objeto como `{"main":[]}`. Cada clave corresponde a un ID permitido y su valor contiene derechos `{"right":"read","region":"main/data"}` o `{"right":"invoke","region":"child"}`.

```bash
PYTHONPATH=benchmarks python3 -B -m m04.cli build --profile m04-region-v1 --policy politica.json --repair < propuesta.json
```

La salida estándar contiene el artefacto canónico. Los diagnósticos y las reparaciones aplicadas se reportan en stderr.

### Protocolo para comparar con un modelo

El verificador local usa un emisor de prueba reproducible. El arnés admite además un adaptador ejecutable de confianza:

```bash
PYTHONPATH=benchmarks python3 -B -m m04.benchmark --provider /ruta/al/adaptador --model ID_DEL_MODELO
```

Cada invocación del adaptador recibe un JSON por stdin con `model`, `seed`, `temperature`, `max_output_tokens`, `response_schema` y `messages`. Devuelve un JSON con `model` y `text`, y opcionalmente `input_tokens`, `output_tokens`, `model_ms` y `cost_usd`. El adaptador aplica el esquema y el presupuesto en el proveedor real. El arnés verifica el identificador del modelo y el tope de salida si el adaptador reporta tokens. Las métricas ausentes se registran como nulas. Cada par usa el mismo modelo, semilla, temperatura y máximo de propuestas. El oráculo de pruebas se mantiene fuera del prompt. El historial de reparación comparte el diagnóstico, sin revelar los vectores de prueba.
