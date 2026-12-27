# Fase 13 — Autoría de componentes MRG

El anfitrión entrega un catálogo F12 y una tarea. La tarea fija módulo, identidad del componente, nombres y tipos de los argumentos, salidas, presupuesto, aliases de llamada y recursos permitidos. También indica si la propuesta incorpora un componente o actualiza uno publicado. La IA escribe únicamente el cuerpo y sus resultados.

## Entradas

- **Estructurada.** Un objeto JSON con `steps` y `result`. Cada paso tiene un ID local y una operación entre `literal`, `add`, `less`, `read` y `call`. Los operandos referencian argumentos o pasos previos por nombre. El comando `schema` emite la forma de propuesta derivada de la tarea.
- **Textual.** Una función escrita en un subconjunto de Python. Admite asignaciones simples, referencias, literales, suma, comparación estricta, llamadas a aliases o recursos autorizados y retorno individual o en tupla. El constructor inspecciona el AST y traduce el cuerpo a F12. El código Python de la propuesta jamás se ejecuta.

Ambas entradas pasan por el mismo enlace de componentes. Comparten los tipos U24 y Bool, presupuesto, semántica de overflow y permisos externos de invocación. En este perfil inicial, las propuestas solo pueden referenciar el puerto cero de un resultado de llamada. El componente completo puede devolver varios valores.

## Diagnóstico y reparación

Un rechazo devuelve etapa, código, componente y ubicación cuando existe. La ubicación usa el ID simbólico de paso en JSON y el número de línea en texto. El constructor acepta como opción retirar un único cerco Markdown que envuelve la propuesta completa y valida de nuevo. La reparación semántica requiere otra propuesta escrita por la IA. El adaptador de comparación puede enviar el diagnóstico en una segunda solicitud. La tarea y los permisos se mantienen fijos y los vectores del oráculo quedan fuera del mensaje.

La edición publicada conserva el ámbito y pasa por la actualización de fase 12 y M03. El constructor devuelve el catálogo validado y la versión alcanzada en memoria. La ejecución sigue requiriendo los permisos explícitos de fase 12. El formato de salida es el catálogo de componentes F12.
