# B016-H5 — Validación local y rendimiento

**PASS local.** Se cumple la puerta A4 del plan R2 para el perfil integrado B016-H4-E en Linux x86-64. H5 incorpora el corpus, los controles y el arnés en [benchmarks/h5](../benchmarks/h5), el [verificador](../tests/b016h5_verify.sh), el [ADR](../decisions/ADR-0016H5.md), las [mediciones](B016H5_MEDICIONES.json) y el [manifiesto SHA-256](B016H5_MANIFEST.sha256).

## Corrección

El intérprete independiente coincidió con MRG en valor y estado para 16.024 vectores de 35 programas. La campaña cubrió 11 programas estables y 24 generados con regiones, préstamos, transferencias, ramas y ciclos. Cinco cargas también coincidieron con C y Rust optimizados. En total se comprobaron 27.624 ejecuciones válidamente enmarcadas y 75 casos adicionales de E/S parcial. El corpus observó los seis estados de la ABI. Las pruebas preexistentes de H4-E pasaron de nuevo.

## Rendimiento

Se midió en un AMD Ryzen 9 PRO 7940HS, CPU lógica 0, con GCC 15.3.0 y rustc 1.99.0 optimizados para la CPU nativa. Cada celda de ejecución contiene **p50 / p95 / p99 / MAD** de 93 muestras. MAD es la desviación absoluta mediana. Cada lote usa 512 entradas y el mismo arnés con verificación del resultado.

### Cálculo en lotes (ns por operación)

| Carga | Perfil | MRG | C -O3 | Rust opt=3 |
|---|---|---:|---:|---:|
| Suma | Éxitos | 3.23 / 4.47 / 7.28 / 0.00 | 1.22 / 1.23 / 2.07 / 0.00 | 1.42 / 1.44 / 1.68 / 0.01 |
| Suma | Mixto | 3.30 / 3.32 / 5.12 / 0.00 | 1.49 / 1.50 / 2.58 / 0.00 | 1.49 / 3.07 / 18.01 / 0.00 |
| Despacho | Éxitos | 22.49 / 24.26 / 27.32 / 0.38 | 1.91 / 1.93 / 3.37 / 0.00 | 1.89 / 1.89 / 2.62 / 0.00 |
| Despacho | Mixto | 18.62 / 19.76 / 24.76 / 0.37 | 1.92 / 1.95 / 2.18 / 0.01 | 1.91 / 1.91 / 2.16 / 0.01 |
| Flujo | Éxitos | 44.41 / 47.13 / 56.01 / 0.51 | 1.52 / 5.55 / 5.68 / 0.01 | 2.04 / 2.05 / 10.85 / 0.01 |
| Flujo | Mixto | 34.12 / 35.02 / 47.28 / 0.20 | 2.13 / 2.13 / 12.95 / 0.00 | 2.40 / 3.00 / 3.44 / 0.09 |
| Transferencia | Éxitos | 26.14 / 27.69 / 40.08 / 0.13 | 1.44 / 2.12 / 2.67 / 0.01 | 1.84 / 1.85 / 2.39 / 0.00 |
| Transferencia | Mixto | 21.52 / 22.39 / 33.35 / 0.12 | 2.09 / 2.10 / 2.62 / 0.00 | 2.12 / 2.13 / 3.26 / 0.00 |
| Ciclo | Éxitos | 10189.08 / 11427.08 / 11475.37 / 317.06 | 3.52 / 3.60 / 3.76 / 0.06 | 4.56 / 7.40 / 7.79 / 2.45 |
| Ciclo | Mixto | 7274.89 / 8216.53 / 9374.44 / 130.73 | 1.76 / 4.50 / 5.21 / 0.02 | 1.58 / 1.76 / 2.27 / 0.00 |

### Proceso autónomo (µs por solicitud)

| Carga | Perfil | MRG | C -O3 | Rust opt=3 |
|---|---|---:|---:|---:|
| Suma | Éxitos | 187.27 / 387.11 / 589.33 / 23.82 | 187.75 / 313.48 / 538.29 / 21.22 | 183.35 / 339.72 / 552.00 / 23.60 |
| Suma | Mixto | 186.13 / 397.11 / 807.14 / 19.99 | 190.89 / 473.67 / 645.83 / 30.13 | 192.88 / 450.05 / 593.61 / 26.51 |
| Despacho | Éxitos | 201.24 / 324.41 / 397.23 / 31.57 | 188.32 / 335.20 / 472.90 / 26.95 | 193.81 / 326.76 / 510.61 / 25.51 |
| Despacho | Mixto | 180.58 / 349.77 / 601.58 / 17.55 | 179.00 / 270.86 / 355.90 / 13.65 | 178.61 / 336.65 / 539.10 / 15.09 |
| Flujo | Éxitos | 200.45 / 351.20 / 401.12 / 25.15 | 195.72 / 343.74 / 482.51 / 24.42 | 190.28 / 341.20 / 476.93 / 20.00 |
| Flujo | Mixto | 186.54 / 324.90 / 418.56 / 19.89 | 186.92 / 328.87 / 443.23 / 19.22 | 193.39 / 384.61 / 535.10 / 27.01 |
| Transferencia | Éxitos | 180.06 / 359.90 / 476.85 / 16.93 | 187.38 / 352.58 / 457.45 / 16.95 | 182.71 / 286.80 / 413.40 / 14.71 |
| Transferencia | Mixto | 179.65 / 348.93 / 491.89 / 19.75 | 183.72 / 332.47 / 653.62 / 20.05 | 176.68 / 385.70 / 700.11 / 12.50 |
| Ciclo | Éxitos | 208.29 / 523.33 / 654.60 / 24.78 | 210.63 / 448.64 / 605.58 / 30.63 | 202.25 / 456.54 / 576.34 / 28.46 |
| Ciclo | Mixto | 210.74 / 373.78 / 529.87 / 24.20 | 212.33 / 411.65 / 565.14 / 33.12 | 209.42 / 459.25 / 577.29 / 27.33 |

El proceso completo dio medianas de 177–212 µs entre las tres implementaciones. El costo de crear el proceso y hacer la E/S reduce la visibilidad de las diferencias del cálculo. En lotes, C y Rust tuvieron menor mediana en todos los perfiles. Para el flujo con entradas exitosas, MRG tardó 44,41 ns por operación, C 1,52 ns y Rust 2,04 ns. Para el ciclo exitoso de 4.096 vueltas, MRG ejecuta las iteraciones y tarda 10,19 µs por operación. C y Rust condensan el ciclo de lectura pura en comprobaciones equivalentes y tardan 3,52 y 4,56 ns. Esa diferencia identifica una optimización concreta para el compilador integrado.

El RSS pico observado para el proceso autónomo fue de 1.464 a 1.488 KiB. En lotes fue de 1.572 a 1.760 KiB, incluido el arnés. Son máximos reportados por Linux para los procesos completos. El JSON conserva el desglose por carga, perfil y lenguaje, las muestras y el número de entradas exitosas.

## Compilación y tamaño

Las celdas triples siguen el orden **MRG / C / Rust**. Se midieron 11 compilaciones hasta ELF por carga e implementación. Las muestras de compilación cruda, p95, p99 y MAD están en el JSON.

| Carga | Compilación p50 (ms) | Auditoría MRG p50 (ms) | ELF completo (B) | ELF stripped (B) | RSS pico de compilación (KiB) |
|---|---:|---:|---:|---:|---:|
| Suma | 3.06 / 28.35 / 56.10 | 45.04 | 1360 / 1072 / 1128 | 680 / 800 / 840 | 4408 / 29888 / 120120 |
| Despacho | 3.39 / 28.85 / 60.06 | 45.81 | 2144 / 1168 / 1208 | 1232 / 888 / 912 | 4492 / 29892 / 118172 |
| Flujo | 4.47 / 32.66 / 62.26 | 56.27 | 8696 / 1184 / 1216 | 4448 / 912 / 920 | 4508 / 29872 / 120160 |
| Transferencia | 4.24 / 31.57 / 62.08 | 55.57 | 8696 / 1136 / 1168 | 4448 / 856 / 872 | 4372 / 29840 / 123636 |
| Ciclo | 4.14 / 31.54 / 61.00 | 56.10 | 8696 / 1112 / 1144 | 4448 / 840 / 848 | 4452 / 29864 / 121756 |

El compilador MRG preconstruido emitió los ELF en 3,06–4,47 ms de mediana. La auditoría estructural posterior costó 45,04–56,27 ms. Construir el compilador de H4-E en frío tomó 2,74 s y registró un RSS pico de 202.708 KiB. El tamaño de MRG incluye las funciones del archivo fuente integrado, mientras que los controles se enlazan con recolección de secciones. Los tamaños corresponden a los archivos ejecutables completos, con una segunda medición al quitar símbolos.

## Reproducción y alcance

```bash
bash tests/b016h5_verify.sh
bash tests/b016h5_verify.sh --record /tmp/b016h5-otra-campana.json
bash tests/b016h4e_verify.sh
bash tests/verify.sh
```

La segunda orden requiere un nombre de salida nuevo. El arnés usa una afinidad predeterminada obtenida del proceso actual y permite seleccionar una CPU disponible con `MRG_H5_CPU`. La semilla, el sistema y los flags completos quedan en el JSON. Las cifras describen este corpus y esta máquina. Los procesos cortos incluyen el costo del arnés y de la E/S, y cada comparación en lotes incluye una llamada y la acumulación del checksum.

El corpus comprueba la semántica observable de la ruta matriz, IR y ELF al cambiar regiones y entradas. H5 aporta evidencia al motor y un banco reproducible para evaluar futuros cambios de MRG. La facilidad de programar en MRG se estudia con las pruebas de autoría de M04. Para revertir H5 se pueden retirar su manifiesto y los archivos enumerados en él.
