# Catálogo modular de componentes

**Base.** Fase 12 del plan R2, M02 y M03. **Leyes.** L04, L05, L13–L19, R29.

Se añade un perfil aislado para módulos, jerarquías, recursos e importaciones explícitas. El enlazador traduce sus componentes a definiciones M02 y mantiene una sola definición por ID. Las aplicaciones enlazan por referencia y pueden usar distintos argumentos. Los registros de recursos comparten el mismo directorio con las definiciones.

El perfil reutiliza la validación semántica y la ejecución de M02 y la publicación de M03. La comparación contra un catálogo candidato completo mantiene el cambio de componente dentro del ID autorizado. M03 publica tras revalidar los dependientes del cambio y conserva las instantáneas anteriores. El cotizador permite comprobar el comportamiento, la autoridad y la reutilización con entradas dinámicas.

El sobre JSON mantiene la entrega auditable en esta etapa. Los experimentos de autoría RGB y ejecución nativa continúan mediante sus perfiles versionados. El experimento de peso compara dos sobres equivalentes de instrumentación, uno compartido y otro con el catálogo repetido por aplicación. Incluye metadatos y argumentos de las aplicaciones.
