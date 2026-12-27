# Planificador de cajas de despacho

Programa escrito en celdas Matricial RGB del perfil B016-A 2. Recibe **unidades por pedido** y **cantidad de pedidos**. Devuelve cuántas cajas de 24 unidades se deben preparar. La versión de despacho añade una caja de contingencia por cada diez cajas normales iniciadas. Un pedido de volumen cero requiere cero cajas.

| Fuente MRG | Comportamiento |
|---|---|
| [01_base.mrg](01_base.mrg) | Cajas normales, con redondeo hacia arriba de la caja parcial. |
| [02_reserva_con_fallo.mrg](02_reserva_con_fallo.mrg) | Añade reserva. El borrador presenta un fallo controlado cuando queda un grupo parcial de diez cajas. |
| [03_despacho.mrg](03_despacho.mrg) | Despacho final con reserva redondeada hacia arriba. |

Por ejemplo, 24 unidades por pedido y 11 pedidos requieren 11 cajas normales y 2 de reserva. El programa final devuelve 13.

## Inspección por coordenada y nombre

Desde la raíz del proyecto:

```bash
python3 -B benchmarks/m04_practica/program.py despacho --tramo reserva
bash tests/m04_practica_verify.sh
```

El inspector lee el RGB del archivo y aplica la tabla de símbolos del ejemplo. El verificador compila las tres fuentes a ELF Linux x86-64 en una copia temporal y ejecuta cada versión contra un oráculo independiente.

La interfaz binaria del ejecutable B016-A recibe dos U24 little-endian por stdin y devuelve un U24 little-endian por stdout. Una entrada incompleta retorna estado 1. Un volumen calculado fuera de U24 retorna estado 2. El redondeo del caso válido de volumen máximo opera sobre el residuo para evitar desbordar al sumar el sesgo.

Para ejecutar la fuente final con un compilador B016-A ya construido, se le pasa la ruta a la fuente y un destino ELF nuevo:

```bash
"$MRG_CLI" compile examples/m04_despacho/03_despacho.mrg -o /tmp/despacho.elf
printf '\030\000\000\013\000\000' | /tmp/despacho.elf | od -An -tu1
```

La salida esperada para ese ejemplo es `13 0 0`.
