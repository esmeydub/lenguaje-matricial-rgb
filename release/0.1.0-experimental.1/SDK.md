# SDK de MRG 0.1.0-experimental.1

## Comandos

| Comando | Entrada y resultado |
|---|---|
| `sdk/mrg inspect FUENTE` | Informa identificador y bytes. La inspección identifica la cabecera o etiqueta; la validación completa ocurre al usar el perfil. |
| `sdk/mrg compile FUENTE DESTINO` | Compila MRGE0001 y publica un ELF auditado en una ruta nueva. |
| `sdk/mrg eval FUENTE A B --fuel N` | Compila temporalmente MRGE0001 y ejecuta el candidato auditado. Devuelve JSON con `value` y `status`. |
| `sdk/mrg data-plan FUENTE --length N` | Estima los costos CPU/GPU para un vector. En matrices usa `--shape M K N`. |
| `sdk/mrg data-run FUENTE SALIDA ENTRADAS…` | Ejecuta un perfil de datos. Acepta `--backend auto\|cpu\|software\|integrated\|discrete`. Usa `--shape M K N` para matrices. |
| `sdk/mrg catalog FUENTE` | Enlaza el catálogo F12 e identifica sus exportaciones. |
| `sdk/mrg open FUENTE` | Abre MRGUI001 o MRGADM01 en GTK. MRGADM01 requiere `--db RUTA`. |
| `sdk/mrg verify-tree` | Comprueba los manifiestos desde la raíz de la versión. |

Las rutas se interpretan desde el directorio de trabajo del usuario. Los programas ejecutados mediante `eval` se compilan en la operación. El SDK requiere destinos nuevos para los binarios y los vectores de salida. La base administrativa se puede reabrir y actualizar. Un rechazo del SDK tiene código distinto de cero. El estado del programa aparece en la salida de `eval` y se interpreta según su ABI. La ruta Vulkan explícita puede devolver 77 si la clase solicitada carece de dispositivo elegible.

## API Python

Para importar el SDK desde otro directorio, agrega `<ruta-del-proyecto>/sdk` a `PYTHONPATH`. El SDK localiza el resto del árbol fuente desde el módulo. [Ejemplo ejecutable](../../examples/mrg_sdk/primeros_pasos.py).

| Función o método | Resultado |
|---|---|
| `identify(path)` | Diccionario de identificación del formato. |
| `write_u32(path, values)`, `read_u32(path)` | Codifican y leen palabras u32 little-endian. |
| `read_vector(path)`, `read_reduction(path)` | Leen pares valor/estado del perfil indicado. |
| `Client.compile(source, output)` | Escribe el ELF comprobado y devuelve el mensaje del backend. |
| `Client.evaluate_cpu(source, first, second, fuel)` | Devuelve `(value, status)`. |
| `Client.run_data(source, inputs, output, shape=None, backend="auto", repeat=1)` | Escribe el resultado y devuelve el backend utilizado y sus datos observados. Forma y opciones se pasan por nombre. `repeat` corresponde a las rutas `auto` y `cpu`. |
| `Client.plan(source, length=None, shape=None, repeat=1)` | Devuelve la predicción del selector. |
| `Client.inspect_catalog(source)`, `Client.run_component(source, entry, values, grants=…, fuel=…)` | Validan el catálogo o ejecutan una exportación con concesiones explícitas. |
| `Client.author_schema(task)`, `Client.build_component(task, source, proposal, mode="structured", repair=False)` | Entregan un esquema o catálogo F12 validado. El productor dicta el cuerpo y la tarea fija el ámbito. |
| `Client.open_window(source, database=None)` | Abre la interfaz y retorna tras cerrar la ventana. |

`MRGError` informa errores de los procesos de perfil y conserva su código en `status`. Las entradas que rechaza el SDK directamente generan `ValueError` u `OSError`. Las propuestas rechazadas por el constructor devuelven el diagnóstico del perfil en el mensaje.

## Contratos versionados

| Identificador | Contrato y ejemplo |
|---|---|
| MRGE0001 | [Especificación CPU y ABI](../../spec/MRGE0001.md) · [Despacho](../../examples/mrg_h4e/despacho.mrg) |
| MRGV0001 | [Suma vectorial](../../spec/MRGV0001.md) · [Ejemplo](../../examples/mrg_gpu/suma_vectores.mrg) |
| MRGR0001 | [Reducción](../../spec/MRGR0001.md) · [Ejemplo](../../examples/mrg_gpu/reducir_suma.mrg) |
| MRGM0001 | [Producto de matrices](../../spec/MRGM0001.md) · [Ejemplo](../../examples/mrg_gpu/multiplicar_matrices.mrg) |
| MRG-COMPONENTS-1 | [Componentes F12](../../spec/COMPONENTES_F12.md) · [Fusión F14](../../examples/mrg_component_collaboration/README.md) |
| MRGUI001 | [Interfaz](../../spec/MRGUI001.md) · [Cotizador](../../examples/mrg_ui/README.md) |
| MRGADM01 | [Administración](../../spec/MRGADM01.md) · [Pedidos](../../examples/mrg_admin/README.md) |

Este corte fija los identificadores, la sintaxis de archivo y las ABI documentadas. Los cambios incompatibles se publicarán con una nueva versión de contrato. El formato continúa siendo experimental. Las propuestas del [constructor F13](../../spec/AUTORIA_COMPONENTES_F13.md) y la [selección F11](../../spec/HETEROGENEO_F11.md) tienen contratos propios.
