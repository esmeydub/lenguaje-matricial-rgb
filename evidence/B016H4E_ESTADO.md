# B016-H4-E — Fuente integrada y ELF auditado

**Base.** M01, M02, B016-H4-C2 y B016-H4-D.  
**Estado.** PASS local para MRGE0001, ELF experimental Linux x86-64. H5 conserva sus requisitos de rendimiento y validación ampliada.

## Resultados

- Se decodificaron y compilaron 11 fuentes matriciales. Incluyen flujo perezoso, ciclos de hasta 4096 iteraciones, lecturas y escrituras prestadas, transferencias de propiedad, límites de índice, agotamiento, suma, resta y un despacho con reserva.
- El auditor independiente recorrió todas las instrucciones de .text en cada ELF. Comprobó estructuras y permisos del ELF, ABI, saltos y llamadas directos, slots escalares, guardas de índices, región de memoria, saneamiento del retorno y presupuestos físicos.
- Pasaron 3 740 comparaciones por modo entre resultado/estado del ELF y el intérprete independiente: 1 328 éxitos, 180 desbordamientos, 86 divisiones entre cero, 440 entradas fuera de rango, 1 167 agotamientos y 539 errores de índice.
- Se rechazaron 8 fuentes inválidas y 13 ELF alterados. Los negativos incluyen W+X, pila ejecutable, discrepancia de sección, desalineación del marco, inicializadores que comparten slot, acceso fuera del marco, una instrucción ajena a la plantilla y saltos hacia bytes intermedios o hacia el interior de una guarda. El negativo semántico cotejó un ELF de resta válido estructuralmente con la fuente de suma y detectó la diferencia.
- Debug y release produjeron las mismas fuentes, ELF y resultados. La demostración incluida devolvió 13 cajas para 264 unidades y una capacidad de 24. Una entrada truncada devolvió estado de proceso 111.

Ejecutar bash tests/b016h4e_verify.sh desde la raíz. Los manifiestos se validan antes y después. Cargo usa una copia temporal con locked, offline y -Dunsafe-code. La demostración publicada se compara byte por byte con la recompilación.

**Trazabilidad.** La entrada de usuario, las funciones y el control quedan en una fuente matricial autónoma de este perfil. La IR conserva los contratos de región y propiedad de los bloques anteriores. La validación semántica es diferencial y está acotada al corpus. El manifiesto enumera los archivos nuevos para verificarlos o retirarlos selectivamente.
