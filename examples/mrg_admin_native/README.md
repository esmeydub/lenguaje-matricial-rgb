# Pedidos con descuento nativo editado por región

El ejemplo aplica un **10 % de descuento** a partir de **10 000 centavos de subtotal**. Se redondea la rebaja hacia abajo a centavos enteros. Un subtotal de 9 999 conserva su valor. Uno de 10 000 termina en 9 000. El subtotal se calcula primero con el catálogo de pedidos existente, incluidos sus recargos.

## Inspeccionar, editar y compilar

Desde la raíz del proyecto:

```bash
demo=examples/mrg_admin_native
sdk/mrg regions "$demo/base.mrg" "$demo/regiones.json"
work=$(mktemp -d)
sdk/mrg region-build "$demo/base.mrg" "$demo/regiones.json" \
  "$demo/descuento.json" "$work/compilado" --allow pedidos/descuento
```

`regions` devuelve la revisión del archivo, los nombres de sus filas y la expresión de las regiones editables. El mapa de nombres y `--allow` los fija el anfitrión. La propuesta debe coincidir con la región autorizada y la revisión inspeccionada. Cada paso declara su operación y sus operandos por nombre. La salida de la expresión debe ser U24. Esta versión del editor admite filas escalares de una expresión con dos entradas U24, aritmética comprobada, comparaciones y selección. Los diagnósticos identifican la región y el paso cuando corresponde.

La edición escribe los nuevos registros RGB de `pedidos/descuento` y conserva el contenido de la fila `pedidos/cotizacion`. El ancho puede crecer y añadir relleno a las filas. El compilador existente valida la matriz y audita el ELF antes de publicar ambos archivos en un directorio nuevo. El ejemplo incluye el resultado en [programa.mrg](compilado/programa.mrg) y [programa.elf](compilado/programa.elf).

## Ejecutar la regla o abrir Pedidos

El ELF de Linux x86-64 lee el subtotal, una palabra reservada y el presupuesto como tres u32 little-endian. Devuelve el total y el estado como dos u32 little-endian.

```bash
python3 - <<'PY'
import struct
import subprocess

elf = "examples/mrg_admin_native/compilado/programa.elf"
out = subprocess.check_output([elf], input=struct.pack("<III", 10000, 0, 20))
print(struct.unpack("<II", out))
PY
```

La salida esperada es `(9000, 0)`. Para usar la regla desde la ventana de pedidos con GTK 3:

```bash
sdk/mrg open examples/mrg_admin/sistema.mrg --db "$HOME/pedidos-mrg.sqlite" \
  --quote-source examples/mrg_admin_native/compilado/programa.mrg
```

El SDK compila y audita la regla al abrir la aplicación. El anfitrión GTK sigue usando los permisos del catálogo F12 y conserva la interfaz y el almacén SQLite. Solo se aplica el descuento a las cotizaciones nuevas. Los importes ya guardados conservan su valor. Si falla la regla nativa, la operación se rechaza antes de escribir el pedido.

## Pruebas

```bash
python3 -B tests/native_orders_regions.py
GDK_BACKEND=x11 xvfb-run -a /usr/bin/python3 -B tests/native_orders_regions.py --gtk
```
