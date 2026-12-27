# Plan Maestro de MRG — Entregas en Codex

Para el trabajo en Codex, la entrega de cada bloque es el árbol local del proyecto. Esta adenda sustituye, en ese entorno, el protocolo de empaquetado para traslado entre chats descrito en la sección 7 de R2.

Cada bloque incorpora sus archivos, pruebas, evidencias y manifiesto de integridad directamente en el proyecto. Los manifiestos de los bloques estables se comprueban antes y después de integrar. Los pasos de compilación y prueba que requieran aislamiento se ejecutan en una copia temporal. La evidencia registra el resultado y el comando de verificación desde la raíz del proyecto.

Un TAR de entrega se prepara únicamente si el usuario lo solicita expresamente.
