# Corte experimental del SDK

**Base.** R2 fase 18, backend canónico CPU, perfiles GPU, fases 11 a 16 y auditoría F17. **Leyes.** L01, L04, L10, L12–L19.

Se crea el corte 0.1.0-experimental.1 en el árbol fuente. El SDK identifica y despacha siete perfiles mediante una interfaz pública y codecs little-endian. Los validadores, compiladores y ejecutores siguen siendo los bloques versionados. El comando `eval` recibe una fuente, compila el candidato en un temporal y llama a la ruta auditada. La interfaz también expone selección de backend, componentes, autoría y las dos aplicaciones de escritorio.

Las pruebas comprueban la API y la CLI desde otro directorio y una copia temporal sin cachés de compilación. La matriz distingue entornos probados, dependencias y alcance de cada perfil. Los archivos de la versión y el manifiesto facilitan la preparación de la publicación futura. La versión permanece local.
