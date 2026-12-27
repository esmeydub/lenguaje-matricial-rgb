# Backend CPU de Matricial RGB

La ruta canónica del perfil integrado MRGE0001 compila una fuente `.mrg` a un ELF autónomo para Linux x86-64. Desde la raíz del proyecto:

```bash
backends/cpu/mrg compile examples/mrg_h4e/despacho.mrg /tmp/despacho.elf
```

El destino debe ser nuevo. Para compilar se usa Python 3.10 o posterior, Cargo y Rust, GNU `as`, `ld` y `objdump`. Cargo opera sin acceso a red y respeta el lockfile del backend.

La fuente se lee una vez. El backend decodifica MRGE0001, valida y asigna la IR integrada, aplica la optimización de lecturas invariantes, emite instrucciones x86-64 y enlaza el ELF. El controlador contrasta el candidato con la referencia H4-E y con el intérprete de la fuente antes de publicar el ejecutable.

El ejecutable lee tres enteros sin signo de 32 bits en orden little-endian por stdin. Son el primer argumento, el segundo argumento y el presupuesto de ejecución. Por stdout devuelve dos campos del mismo tipo, el valor y el estado. La entrada incompleta termina con código de proceso 111. El contrato de estados e instrucciones del perfil está en [MRGE0001](../../spec/MRGE0001.md).

```bash
bash tests/cpu_canonical_verify.sh
```
