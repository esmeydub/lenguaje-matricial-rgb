# Fase 12 — Sistema de componentes

**PASS local.** El catálogo de [cotización](../examples/mrg_components/cotizador.json) ejecuta dos instancias de un componente exportado y consume un recurso privado. La ruta de composición usa las definiciones regionales M02. La publicación por versión y generación usa M03.

La aplicación dio 314 para entradas de 100 y 200. El cambio autorizado del recargo de 7 a 9 produjo 318 y revalidó cuatro regiones. La instantánea anterior siguió dando 314. Cambiar el cuerpo de la función interna con el mismo contrato produjo 336 y revalidó tres regiones. Dos cambios competidores sobre la misma versión produjeron una publicación y un rechazo por versión anterior.

| Representación equivalente | Bytes para 100 aplicaciones |
|---|---:|
| Catálogo compartido por referencia | 17.921 |
| Catálogo duplicado en cada aplicación | 104.938 |

Se ejecutaron las 100 aplicaciones con entradas distintas y se comprobaron sus resultados contra la fórmula del ejemplo. La representación compartida redujo 82,9 % el tamaño de este sobre JSON. Las cifras incluyen el catálogo, puertos, permisos y argumentos. La medición describe estos sobres del laboratorio. [Datos reproducibles](COMPONENTES_F12_MEDICIONES.json).

Las pruebas cubrieron jerarquía, exportaciones privadas, aliases ausentes y sin uso, dependencias cíclicas, firma inválida, autoridad de ejecución y edición, overflow, combustible, edición fuera del ámbito y referencias obsoletas. Pasaron también las regresiones M02, M03, M05 y del selector de fase 11.

```bash
bash tests/components_f12_verify.sh
bash tests/m02_verify.sh
bash tests/m03_verify.sh
bash tests/m05_verify.sh
bash tests/heterogeneous_verify.sh
```

La arquitectura está en el [ADR](../decisions/ADR-COMPONENTES-F12.md). Las publicaciones viven en memoria y el nuevo catálogo se ejecuta en el perfil regional de laboratorio. Se comprobaron los hashes de los 567 archivos preexistentes.
