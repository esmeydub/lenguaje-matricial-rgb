# M05 — Dos IA programan y componen un cotizador de despacho

**Base.** M02, M03, M04 práctica y las entregas estables del backend B016-A.  
**Estado.** PASS local del demostrador de colaboración. La puerta de integración nativa completa de H4-E conserva sus propios requisitos.

## Autoría y artefactos

Se asignaron en paralelo dos agentes de programación de la misma sesión. Cada agente recibió un contrato funcional, permisos sobre una ruta diferente y ninguna tarea sobre los archivos del otro. Los dos entregaron una fuente RGB propia, una forma reproducible de escribir sus píxeles y una prueba local del ELF. El agente integrador programó el anfitrión, el protocolo de intercambio y las pruebas cruzadas.

| Productor | Región | Matriz RGB888 | SHA-256 de la fuente |
|---|---|---|---|
| region_embalaje | embalaje | 2×6, 100 bytes de archivo | c67ae2752f350b81713b81d70eaa6bdf1ed299a5ccaf9f827c6eea01128e4d77 |
| region_tarifa | tarifa | 4×4, 112 bytes de archivo | d3e42a72667ad115219ed60fd01ac2f42230e80191fcf7a25c7c25b4fc86a040 |

Los resultados reportados por las IA autoras fueron 152 casos válidos y tres capacidades cero rechazadas para embalaje, y 302 casos por modo para tarifa, incluidos 162 desbordamientos previstos. La verificación de integración se ejecutó por separado.

## Evidencia reproducible

- Los dos archivos RGB regenerados coinciden byte por byte con las entregas. Los ELF de cada región coinciden entre debug y release.
- El sistema completo se comparó con un oráculo convencional en 177 cotizaciones por modo, con 32 desbordamientos U24 previstos. El corpus incluye cero unidades, límites U24, capacidades distintas y el salto entre pallets completos y parciales. El oráculo calcula ambos redondeos con división entera de precisión arbitraria.
- Pasaron 19 pruebas negativas por modo. Cubren autorización de edición, publicación e invocación, contratos y efectos alterados, enlace incompatible, cambios sobre versiones y generaciones obsoletas, propuestas duplicadas, código corrupto y un cuerpo válido para el compilador con un resultado incorrecto. También comprueban que un lote parcialmente válido no publica ninguna región.
- Dos escritores compitieron desde la misma versión. Se publicó una actualización y la otra fue rechazada como obsoleta. La versión anterior siguió produciendo la misma cotización.
- La interfaz cotizó 1 000 unidades en 42 cajas y calculó 5 750 centavos de costo total a 125 centavos por caja.

Ejecutar bash tests/m05_verify.sh desde la raíz. La compilación se realiza en copias temporales del motor. El manifiesto registra los SHA-256 de los archivos nuevos y permite retirarlos de forma selectiva.

**Trazabilidad.** Se demuestra a dos IA existentes programando dos regiones Matricial RGB que se componen por contrato en un sistema de despacho. El anfitrión aporta autorización, coordinación e interfaz de línea de comandos. Los cálculos funcionales residen en las regiones RGB y corren con el backend nativo estable.
