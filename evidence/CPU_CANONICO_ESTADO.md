# Backend CPU canónico — Regresión local

**PASS local para la ruta integrada MRGE0001 en Linux x86-64.** La integración está descrita en [ADR-CPU-CANONICO](../decisions/ADR-CPU-CANONICO.md). El comando nuevo queda en [backends/cpu/mrg](../backends/cpu/mrg).

| Prueba | Resultado |
|---|---|
| CPU canónico | PASS. Publicó dos ELF y rechazó cuatro casos. El de 4.096 vueltas contiene una lectura en el tramo optimizado. Conserva las fronteras de combustible y límites. El ELF de despacho es idéntico al archivado en H4-E. |
| B016-A | PASS. CLI histórica en debug y release. |
| B016-H4-C1 y C2 | PASS. Control de flujo nativo, propiedad, préstamos y limpieza. |
| B016-H4-D | PASS. Layout fijo y reutilizado, ejecución diferencial, contratos y certificados en debug y release. |
| B016-H4-E | PASS. 11 programas y 3.740 casos por perfil de compilación, con negativos de fuente y de ELF. |
| B016-H5 | PASS. 35 programas, 16.024 vectores, 27.624 ejecuciones nativas y 75 casos de E/S parcial. |
| B016-H5-LOOP | PASS. 44 programas, 18.184 vectores y rechazo de tres ELF modificados. |
| B012 dirigido | PASS. Pruebas de la biblioteca en debug y release, más emisión y desensamblado del binario de 101 bytes del ejemplo B012. |

La ejecución general de `tests/b012_verify.sh` se detiene antes de terminar. El comando histórico `cargo test` descubre `examples/b016h4d_cases.rs` como binario de ejemplo, aunque el archivo auxiliar carece de `main` y usa imports del ejemplo H4-D. Se reprodujo el fallo en una copia temporal sin el nuevo destino de Cargo. La comprobación dirigida ejecutó `cargo test --locked --offline --lib` con y sin `--release`, y `cargo run --locked --offline --release --example b012` en la copia temporal.

Para reproducir la validación de la ruta y los casos cruzados:

```bash
bash tests/cpu_canonical_verify.sh
for suite in b016a b016h4c1 b016h4c2 b016h4d b016h4e b016h5 b016h5_loop; do
    bash "tests/${suite}_verify.sh" || exit
done
bash tests/verify.sh
```

Se comprobaron los SHA-256 de los 500 archivos preexistentes. El [manifiesto](CPU_CANONICO_MANIFEST.sha256) recoge los archivos incorporados para esta entrega y permite retirar la integración sin cambiar bloques anteriores.
