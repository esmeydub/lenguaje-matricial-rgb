# M02 — Composición de regiones

**Base.** M01 y los contratos experimentales de módulos, enlace y ejecución de B016.  
**Estado.** PASS local del contrato inicial de M02.  
**Continuidad R2.** M01 y el contrato inicial de M02 aportan la evidencia de la puerta matricial M1 para el perfil experimental.

## Evidencia

Ejecutar bash tests/m02_verify.sh desde la raíz. Verifica los manifiestos antes y después. El corpus cubre aplicación de subregiones a datos, varios puertos de salida y llamada, reutilización de definiciones, autoridad del anfitrión, delegación explícita, formas de ciclo, tipos incompatibles, efectos y dependencias exactos, y presupuestos y profundidad de llamadas en frontera.

- 46 casos inválidos rechazados con diagnósticos estructurados.
- 528 comparaciones con un grafo plano independiente, combinando límites U24 con presupuestos de 0 a 10. Coincidieron los resultados, errores, unidades restantes y el orden de lecturas.
- 1111 aplicaciones adicionales en el corpus de reutilización de 1, 10, 100 y 1000 instancias. El mismo catálogo contiene dos definiciones y dos datos en cada medición. Los cuerpos se almacenan una vez por definición.

## Medición de la representación

La intervención cambia la forma de referenciar la misma identidad: ruta simbólica frente a índice numérico con tabla de símbolos. Los dos perfiles usan la misma envoltura JSON compacta, los mismos cuerpos, los mismos contratos y la misma lista de aplicaciones. Se cuentan bytes UTF-8. La suma de columnas parciales excluye la estructura de la envoltura, incluida en el total.

| Aplicaciones | Perfil | Directorio y símbolos | Contratos | Cuerpos y datos | Lista de aplicaciones | Total |
|---:|---|---:|---:|---:|---:|---:|
| 1 | Simbólico | 97 | 553 | 835 | 15 | 1576 |
| 1 | Indexado | 104 | 438 | 766 | 11 | 1395 |
| 10 | Simbólico | 97 | 553 | 835 | 148 | 1709 |
| 10 | Indexado | 104 | 438 | 766 | 108 | 1492 |
| 100 | Simbólico | 97 | 553 | 835 | 1640 | 3201 |
| 100 | Indexado | 104 | 438 | 766 | 1240 | 2624 |
| 1000 | Simbólico | 97 | 553 | 835 | 18 342 | 19 903 |
| 1000 | Indexado | 104 | 438 | 766 | 14 342 | 15 726 |

La hipótesis de reutilización se cumple en ambos esquemas: los bytes de cuerpos y contratos permanecen constantes al crecer el número de aplicaciones. Las referencias simbólicas ocupan más bytes en este corpus. La métrica corresponde al artefacto serializado de laboratorio. El tamaño de un ejecutable nativo queda pendiente de la integración de H4-E.

**Trazabilidad.** M02 hace explícita la interfaz que una región ofrece a otros productores y permite validar una composición por identidad sin ajustar opcodes ni reglas espaciales. El manifiesto M02 registra los hashes de los archivos nuevos, también aptos para una retirada selectiva.
