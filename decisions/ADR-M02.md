# ADR-M02 — Identidad explícita y autoridad por llamada

**Estado.** Adoptado en el laboratorio M02.  
**Leyes.** L04, L08–L10, L13–L17 y R21–R29.

La composición necesita un vínculo estable entre la selección de una subregión y la interfaz que consume el llamador. M01 demostró que la adyacencia puede expresar esa relación en el raster. La composición de M02 elige IDs explícitos para que los cambios de disposición tengan un contrato independiente y la selección se pueda comprobar antes de ejecutar.

Se eligieron definiciones compartidas con puertos tipados, dependencias directas y un grafo acíclico. Las llamadas delegan permisos exactos y cada consumidor declara el efecto transitivo y la cota de trabajo. El único efecto del perfil es leer un dato inmutable por ID. Los marcos comparten el contador de la aplicación y cobran cada invocación de un cuerpo compartido.

Se midieron dos representaciones con la misma cantidad de cuerpos, información de contrato y aplicaciones. Los índices empiezan con el costo de una tabla de símbolos y reducen el costo de aristas y sitios de aplicación en este corpus. Se conserva el ID simbólico como identidad y se admite investigar índices como representación de enlace. M03 puede usar las dependencias directas para estudiar la invalidación transitiva. La representación binaria final requiere evidencia de H4-E.
