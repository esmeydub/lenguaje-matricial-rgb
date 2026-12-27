# Fase 13 — Constructor, diagnóstico y comparación textual

**PASS local.** El [constructor](../engine/component_authoring/README.md) integra propuestas de autoría con las reglas de [fase 12](../spec/COMPONENTES_F12.md). Las [cuatro tareas](../examples/mrg_component_authoring/TAREAS.md) cubren tres componentes nuevos y una edición localizada. Codex escribió cada propuesta en los dos perfiles, alternando el orden de autoría. La edición se publicó en la versión 1 y cambió el total de 314 a 319 en el ejemplo de ejecución.

| Medida | JSON estructurado | Sintaxis textual de Python |
|---|---:|---:|
| Propuestas aceptadas en el primer intento | 4 de 4 | 4 de 4 |
| Casos funcionales verificados | 256 | 256 |
| Total de bytes de las cuatro propuestas | 1.018 | 352 |

En cada par se produjo el mismo catálogo canónico. Ambos perfiles superaron las pruebas con dos valores del recurso, trazas, fronteras U24 y entradas variables. El texto fue 65,4 % más corto que el JSON explícito para estas tareas. El formato estructurado aporta un esquema por tarea e IDs para localizar errores. La campaña es exploratoria. Una misma sesión de Codex escribió ambas representaciones y conocía las tareas. El servicio Ollama local no estaba disponible. Por ello el reporte conserva nulos para tokens, tiempo de generación y costo y registra de forma individual el tiempo local del constructor. [Propuestas y mediciones crudas](COMPONENTES_F13_COMPARACION.json).

Las pruebas rechazaron referencias futuras, aliases fuera de alcance, llamadas con firma incorrecta, campos duplicados, operaciones textuales fuera del subconjunto y cambios del presupuesto publicado. Se verificaron dos reparaciones de cercos Markdown. La prueba controlada del adaptador envió el diagnóstico y comprobó ocho reintentos exitosos. Esas respuestas controladas se excluyen de la comparación de autoría.

```bash
bash tests/component_authoring_f13_verify.sh
python3 -B benchmarks/f13/compare.py
bash tests/components_f12_verify.sh
```

Los perfiles estables de M03, M04, autoría práctica y fase 12 pasaron las regresiones. La entrega queda cubierta por el [manifiesto](COMPONENTES_F13_MANIFEST.sha256).
