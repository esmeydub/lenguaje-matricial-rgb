# Despacho con reserva — fuente RGB integrada y ELF

[despacho.mrg](despacho.mrg) contiene dos regiones de código RGB888. Recibe unidades y capacidad por caja. Devuelve las cajas normales más una caja de reserva por cada diez cajas normales iniciadas. El programa emplea llamadas y una región de memoria con préstamo de lectura. [despacho.elf](despacho.elf) es el ejecutable Linux x86-64 que se generó y verificó a partir de esa fuente.

Para regenerar y auditar un ejecutable en una ruta nueva, desde la raíz del proyecto:

```bash
bash benchmarks/h4e/build.sh examples/mrg_h4e/despacho.mrg /tmp/despacho-h4e.elf
```

Para ejecutar el ejemplo incluido y ver el par de salida (cajas, estado):

```bash
python3 - <<'PY'
import struct
import subprocess

entrada = struct.pack("<III", 264, 24, 100)
resultado = subprocess.check_output(["examples/mrg_h4e/despacho.elf"], input=entrada)
print(struct.unpack("<II", resultado))
PY
```

La salida esperada es `(13, 0)`. El tercer valor de entrada es el presupuesto de ejecución. El formato binario se describe en [MRGE0001](../../spec/MRGE0001.md).
