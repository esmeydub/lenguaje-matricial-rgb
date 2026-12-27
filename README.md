# Lenguaje Matricial RGB (MRG)

MRG es un lenguaje de programación binario y matricial diseñado para que **una IA existente pueda escribir, entender y modificar programas**. Su objetivo es que la IA pueda localizar la región que debe cambiar, consultar sus tipos, referencias y permisos, y comprobar el resultado con el compilador y las pruebas.

En los perfiles matriciales, un archivo `.mrg` guarda una cuadrícula de píxeles RGB888. Cada píxel contiene tres bytes y ocupa una posición `(x, y)`. El perfil del archivo define qué significan la posición y los bytes. Por ejemplo, en el [perfil nativo MRGE0001](spec/MRGE0001.md) cada fila identifica una función y las columnas ordenan sus registros. En el [perfil de reducción MRGR0001](spec/MRGR0001.md), el programa tiene una sola fila con tres instrucciones:

| Posición | RGB | Instrucción |
| --- | --- | --- |
| `(0, 0)` | `(1, 0, 0)` | Lee el vector de entrada. |
| `(1, 0)` | `(2, 0, 0)` | Suma sus elementos con un acumulador de 64 bits. |
| `(2, 0)` | `(3, 1, 0)` | Escribe el total y el estado. |

El [plan de propósito](spec/PLAN_MAESTRO_ADDENDUM_PROPOSITO_MRG.md) describe los objetivos del lenguaje. El [ejercicio de autoría M04](evidence/M04_PRACTICA_ESTADO.md) muestra cómo una IA escribió, amplió y corrigió un programa, con el conteo de celdas modificadas y las pruebas de cada cambio.

## Primeros pasos

El SDK se ejecuta desde el árbol fuente. El entorno probado es **Linux x86-64**. Para el ejemplo completo necesitas Python 3, Rust y Cargo, GNU Binutils (`as`, `ld`, `objdump`) y GCC. Las rutas Vulkan requieren además el cargador y las cabeceras de Vulkan, `glslc` y un controlador compatible. Las ventanas requieren GTK 3, PyGObject y una sesión gráfica. Consulta las versiones y los dispositivos probados en la [matriz de compatibilidad](release/0.1.0-experimental.1/COMPATIBILIDAD.md).

Desde la raíz del proyecto:

```bash
sdk/mrg verify-tree
python3 -B examples/mrg_sdk/primeros_pasos.py
```

El ejemplo calcula **13 cajas** para un despacho, obtiene **60** al sumar un vector y devuelve una cotización de **339 centavos** desde un catálogo de componentes.

### Compilar y ejecutar un programa nativo

```bash
sdk/mrg inspect examples/mrg_h4e/despacho.mrg
sdk/mrg eval examples/mrg_h4e/despacho.mrg 264 24 --fuel 100
```

`inspect` identifica el perfil por su cabecera. `eval` valida y compila el programa, audita el ELF y lo ejecuta con 264 unidades, 24 unidades por caja y un presupuesto de 100. El resultado es `{"status": 0, "value": 13}`. Usa `sdk/mrg compile FUENTE SALIDA` para guardar el ELF auditado en una ruta nueva.

### Ejecutar una reducción de vectores

```bash
work=$(mktemp -d)
python3 -c 'import struct, sys; sys.stdout.buffer.write(struct.pack("<III", 10, 20, 30))' > "$work/vector.u32"
sdk/mrg data-run examples/mrg_gpu/reducir_suma.mrg "$work/total.bin" "$work/vector.u32" --backend cpu
PYTHONPATH=sdk python3 -B -c 'import sys; from mrg_sdk import read_reduction; print(read_reduction(sys.argv[1]))' "$work/total.bin"
```

El último comando imprime `(60, 0)`, el total y el estado. Para ejecutar en una GPU dedicada, usa `--backend discrete` y un archivo de salida nuevo. El SDK del árbol de trabajo detecta automáticamente el controlador NVIDIA para esta reducción. `--backend auto` aplica la política calibrada de costos de CPU, GPU y transferencias. [Guía de reducción en NVIDIA](sdk/REDUCCION_NVIDIA.md).

### Abrir las aplicaciones de escritorio

```bash
sdk/mrg open examples/mrg_ui/cotizador.mrg
sdk/mrg open examples/mrg_admin/sistema.mrg --db "$HOME/pedidos-mrg.sqlite"
```

El primer comando abre un cotizador. El segundo abre el demostrador administrativo, que guarda los datos de pedidos en SQLite. Consulta las guías del [cotizador](examples/mrg_ui/) y del [sistema administrativo](examples/mrg_admin/README.md).

## Arquitectura y estructura

`sdk/mrg` identifica el perfil y dirige cada operación a su implementación. El motor regional valida y compone regiones con contratos y dependencias. La ruta nativa decodifica el archivo, comprueba la representación intermedia y emite un ELF auditado. Los perfiles de datos ejecutan operaciones en CPU o Vulkan. Los catálogos de componentes y las aplicaciones de escritorio tienen sus propios ejecutores.

| Carpeta | Qué contiene |
| --- | --- |
| [sdk/](sdk/) | Comando principal `mrg` y API Python `mrg_sdk`. |
| [engine/](engine/) | Núcleo de matrices, formatos, gramática, tipos, grafos y regiones. Incluye el ejecutor de componentes, el constructor de autoría, la colaboración regional y los anfitriones GTK. |
| [backends/](backends/) | [Compilador CPU](backends/cpu/), [emisión ELF](backends/elf/), [operaciones Vulkan](backends/gpu/) y [selector CPU/GPU](backends/heterogeneous/). |
| [examples/](examples/) | Fuentes `.mrg` y catálogos ejecutables, con ejemplos de despacho, GPU, componentes y escritorio. |
| [spec/](spec/) y [decisions/](decisions/) | Formatos, reglas de validación, interfaces binarias (ABI) y decisiones de arquitectura. |
| [tests/](tests/), [benchmarks/](benchmarks/) y [evidence/](evidence/) | Pruebas de regresión, mediciones reproducibles, auditoría y manifiestos de integridad. |
| [release/](release/) | Guías del SDK, compatibilidad y notas por versión experimental. |

## Autoría y cambios por región

El [modelo regional](spec/M02_COMPOSICION_V1.md) define cómo se conectan regiones y qué expone cada una. El [contrato de edición](spec/M03_TRANSFORMACION_V1.md) describe la validación incremental de la región editada y sus dependencias. Para los [catálogos de componentes](spec/COMPONENTES_F12.md), el [constructor](spec/AUTORIA_COMPONENTES_F13.md) comprueba propuestas estructuradas y emite diagnósticos. El [ejemplo de colaboración](examples/mrg_component_collaboration/README.md) muestra dos agentes editando regiones autorizadas de un cotizador y la verificación de permisos y conflictos durante la fusión.

## Pruebas y alcance

```bash
bash tests/verify.sh
bash tests/sdk_f18_verify.sh
bash tests/b016h4e_verify.sh
bash tests/component_collaboration_f14_verify.sh
bash tests/sdk_nvidia_reduction_verify.sh --backend discrete
```

La última prueba requiere una GPU dedicada compatible. Para ejecutar la prueba de reducción con un controlador Vulkan por software, usa `--backend software`.

MRG sigue en etapa experimental. La compilación nativa disponible apunta a Linux x86-64 y Vulkan cubre los perfiles de suma de vectores, reducción y multiplicación de matrices. Consulta las [garantías y sus límites](spec/GARANTIAS_F17.md) y los [resultados de la auditoría](evidence/F17_AUDITORIA.md) antes de usarlo fuera del entorno probado.

- [Referencia del SDK](release/0.1.0-experimental.1/SDK.md)
- [Notas de 0.1.0-experimental.2](release/0.1.0-experimental.2/README.md)
- Licencia Apache-2.0, incluida en `LICENSE`.
