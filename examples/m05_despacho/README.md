# Cotizador de despacho M05

La IA `region_embalaje` escribió una [región MRG de embalaje](embalaje/programa.mrg) que con 1 000 unidades y capacidad 24 devuelve 42 cajas. La IA `region_tarifa` escribió una [región MRG de tarifa](tarifa/programa.mrg) que cobra por caja y añade 250 centavos por cada pallet iniciado de 40 cajas. Con 42 cajas a 125 centavos por caja, el cotizador devuelve **5 750 centavos**.

Desde la raíz del proyecto, ejecutar:

```bash
bash benchmarks/m05/run.sh 1000 24 125
```

La interfaz recibe unidades, capacidad de caja y centavos por caja. Devuelve JSON con esos valores, el número de cajas y el total en centavos. El lanzador prepara el compilador en una copia temporal. Los algoritmos de embalaje y tarifa se ejecutan como dos programas nativos MRG.

```json
{"cajas":42,"capacidad":24,"centavos_por_caja":125,"total_centavos":5750,"unidades":1000}
```

[Contrato de embalaje](embalaje/README.md) · [Contrato de tarifa](tarifa/README.md) · [Contratos de integración](../../spec/M05_COLABORACION_V1.md)

Para reproducir las matrices, la compilación, las pruebas de conflictos y las comparaciones con el oráculo:

```bash
bash tests/m05_verify.sh
```
