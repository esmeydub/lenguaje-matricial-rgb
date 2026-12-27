# ADR-M04 — Esquema regional y control SSA

**Estado.** Constructor y comparación determinista validados localmente. Comparación con inferencia real pendiente.  
**Leyes.** L03, L04, L06, L10, L13–L17 y R21–R30.

Se eligió un esquema JSON restringido para el intercambio con generadores. Las referencias M04 por región y paso se resuelven a los puertos de M02. El control escribe los puertos como referencias SSA numéricas con los mismos contratos. La forma canónica de laboratorio es regional y se usa para comprobar igualdad de ambos resultados.

El permiso efectivo proviene del anfitrión y la reparación automática queda limitada a dos cambios demostrablemente locales del documento. Los cambios semánticos requieren una propuesta nueva. Las ediciones existentes pasan por el almacén M03 y conservan sus contratos publicados.

La medición con propuestas reproducibles aísla los bytes de cada representación y verifica el recorrido de validación, reparación y nueva propuesta. El control SSA fue más compacto en este corpus. La evidencia actual permite usar el constructor regional como herramienta experimental y deja pendiente la comparación de aceptación, tokens, tiempo y costo con inferencia real.
