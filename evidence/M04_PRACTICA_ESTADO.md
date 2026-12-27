# M04 — Autoría, ampliación y corrección de un programa Matricial RGB

**Estado.** PASS del ejercicio de programación directa.  
**Autor de este ejercicio.** El asistente que ejecutó y documentó las tres etapas.  
**Ámbito.** Un planificador de despacho de cajas que produce un resultado utilizado para preparar material. Los tres archivos fuente son matrices RGB888 B016-A que se compilan a ELF y se ejecutan nativamente en Linux x86-64. Esta evidencia continúa el bloque M04 desde el enfoque de la IA como programadora.

## Trabajo realizado

| Etapa | Matriz | Decisión de programación y resultado observable |
|---|---:|---|
| Base | 2×7, 106 bytes | Escribí la multiplicación de unidades por pedidos y el cálculo de cajas parciales con cociente y residuo. El cálculo usa un sesgo sobre el residuo para manejar el volumen máximo representable. |
| Ampliación | 2×10, 124 bytes | Leí la matriz base y seguí las últimas cuatro celdas, desde el redondeo del residuo hasta el retorno. Reutilicé el resultado simbólico del retorno como entrada para la reserva. Conservé las primeras 13 celdas y reemplacé el retorno por una extensión de 6 operaciones y el nuevo retorno. |
| Corrección | 2×10, 124 bytes | Sembré deliberadamente el fallo de redondear hacia abajo la reserva para comprobar una corrección localizada. Diez cajas normales funcionaron. Once dieron 12 en vez de 13. Seguí las cinco celdas del tramo de reserva y cambié el desplazamiento de redondeo de 10 a 1. El sesgo cambió de 0 a 9 y el ejecutable devolvió 13. |

La corrección cambió la celda RGB `(0,7)` de `(1,0,10)` a `(1,0,1)`. Cambió un byte de contenido, en el desplazamiento 104 del archivo, y cuatro bytes del CRC32 del contenedor. Las otras 19 celdas conservan su contenido. La edición comprueba tanto la integridad previa como el valor esperado en la celda y rechaza volver a aplicar el cambio sobre la revisión ya corregida.

## Facilidad observada al programar como IA

- **Entender el resultado de la base fue directo con símbolos.** Las últimas cuatro celdas me dejaron identificar el valor que podía reutilizar. Los nombres `ordinary_boxes` y `partial_box` dieron contexto operativo que el triplete RGB por sí solo no expresa.
- **Ampliar requirió seguir las referencias locales y la forma del contenedor.** La edición conservó 13 celdas y añadió seis operaciones después del cálculo existente. El editor calculó las distancias de referencia al escribir el RGB, de modo que pude trabajar con el significado de cada operando.
- **La corrección fue local una vez conocida la regla de negocio.** Cinco celdas bastaron para seguir la fórmula de la reserva. Seleccioné un símbolo y un valor anterior, y se cambió un píxel. El inspector decodifica toda la matriz pequeña para validar la edición. La localización observada se refiere a las celdas que tuve que interpretar y modificar.
- **La mayor fricción fue preparar el contexto del editor.** El CLI estable verifica y compila el archivo, y el inspector de este ejercicio añade nombres y tramos para la navegación. El caso usa una región ejecutable rectangular con tramos de trabajo simbólicos. Tramos con contratos regionales independientes requieren la integración futura del formato y el motor.

La valoración es cualitativa. Es un caso pequeño programado e inspeccionado por el mismo asistente. La evidencia no mide todavía la facilidad con un sistema grande ni una ventaja frente a C u otro lenguaje. Sí deja medidas concretas de cuántas celdas se conservaron, cuántas se añadieron, qué parte se leyó para cada cambio y qué píxel hizo falta corregir.

## Verificación

```bash
bash tests/m04_practica_verify.sh
```

Se probaron 207 pares de entrada por versión, en debug y release, con un oráculo independiente basado en aritmética entera. Se cubrieron volumen cero, límites y desbordamiento U24, entradas truncadas, múltiplos de la capacidad y grupos completos y parciales de reserva. Se comprobó que los tres ELF fueron idénticos entre debug y release, que el borrador reproduce el fallo previsto y que la versión corregida cumple la regla. También se probaron el CRC inválido, una edición obsoleta y el intento de editar un símbolo que no es constante.
