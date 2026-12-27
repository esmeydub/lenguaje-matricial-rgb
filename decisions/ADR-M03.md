# ADR-M03 — Edición por ID y revalidación transitiva

**Estado.** Adoptado en el laboratorio M03.  
**Leyes.** L04, L09, L13–L17 y R21–R26, R28–R30.

Se adopta una ruta simbólica estable con generación por región y versión por catálogo. El parche sustituye un solo dato o cuerpo de definición y fija los tokens de sus dependencias declaradas. El contrato exportado se conserva para que una edición local siga siendo consumible por las regiones ya enlazadas.

La validación incremental reutiliza el validador de cuerpos de M02. Un índice inverso identifica qué dependientes deben revalidarse cuando cambian valores o costos. Se usa el validador completo de M02 como control sobre la misma propuesta admitida. La publicación ocurre después de la validación y mantiene disponibles las versiones anteriores que un lector esté usando.

El corpus muestra mayor beneficio al cambiar una instancia aislada. Cambiar una definición muy compartida sigue obligando a revisar casi todo el grafo. La ruta incremental conserva esta comprobación y expone cuántas regiones revisó. Quedan por estudiar mapas persistentes y transacciones de varias regiones cuando exista una necesidad medida.
