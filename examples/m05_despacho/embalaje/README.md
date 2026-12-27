# Región MRG de embalaje

La región calcula las cajas necesarias para despachar una cantidad de unidades con una capacidad de caja configurable. Su contrato es `(unidades_totales: U24, capacidad_caja: U24) → cajas: U24`. El dominio de capacidad admitido por el integrador es de 1 a 65 535. Las entradas y la salida usan palabras de tres bytes little-endian. La capacidad cero devuelve estado aritmético 2. Cero unidades con capacidad válida devuelve cero cajas.

El archivo [programa.mrg](programa.mrg) contiene una matriz RGB888 de 2×6 en el perfil B016-A 2. Para redondear, la región calcula el cociente y el residuo, y aplica el sesgo `capacidad_caja − 1` al residuo. El residuo sesgado queda por debajo de dos veces la capacidad y el producto del cociente por la capacidad está acotado por las unidades de entrada. Así puede embalar el valor U24 máximo incluso con capacidad uno.

Desde la raíz del proyecto:

```bash
python3 -B examples/m05_despacho/embalaje/fuente.py emitir /tmp/embalaje.mrg
python3 -B examples/m05_despacho/embalaje/fuente.py inspeccionar examples/m05_despacho/embalaje/programa.mrg
```

El compilador B016-A pasó `check`, `compile` y `verify` en una copia temporal. Comparé el ELF con `divmod` en 152 entradas válidas, incluidos los límites, y comprobé tres rechazos con capacidad cero.
