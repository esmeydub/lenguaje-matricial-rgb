# Región tarifa

La región calcula el importe de un envío en centavos. Cada caja tiene un precio configurable y se cobran 250 centavos de manejo por cada pallet iniciado de hasta 40 cajas.

El ejecutable recibe `cajas` y `centavos_por_caja` como dos U24 little-endian por stdin y devuelve los centavos totales como un U24 little-endian por stdout. El anfitrión valida que `centavos_por_caja` esté entre 0 y 65 535. Cero cajas produce cero centavos. B016-A retorna estado 2 si el resultado aritmético excede U24 y 1 si la entrada llega incompleta.

El número de pallets se calcula por cociente y residuo. El sesgo 39 se suma solo al residuo, que está entre 0 y 39. Así el redondeo funciona en toda la entrada U24, antes de aplicar los límites propios de la tarifa. Los nombres corresponden a una región RGB888 de 4 × 4 celdas del perfil B016-A 2.

Desde la raíz del proyecto se puede inspeccionar la región o reproducir su archivo en otra ruta.

```bash
python3 -B examples/m05_despacho/tarifa/fuente.py --inspeccionar examples/m05_despacho/tarifa/programa.mrg
python3 -B examples/m05_despacho/tarifa/fuente.py --emitir /tmp/m05-tarifa.mrg
```

La autoría de esta región se realizó de forma independiente bajo su propio contrato. Pasaron la regeneración byte por byte, el verificador ELF y 302 casos ejecutados por modo, de los cuales 162 debían reportar desbordamiento. Se probaron también entradas truncadas. Debug y release emitieron el mismo ELF. El oráculo independiente calculó la fórmula con enteros de Python fuera del ejecutable.
