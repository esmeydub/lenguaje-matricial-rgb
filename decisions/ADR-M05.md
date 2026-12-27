# ADR-M05 — Regiones nativas colaborativas para cotizar despachos

**Estado.** Adoptado para el demostrador local.  
**Leyes.** L04, L05, L09, L13–L17 y R22, R25–R29.

Se definieron dos contratos antes de delegar la autoría. Una IA entregó la región de embalaje y otra la región de tarifa. Cada una escribió su matriz RGB dentro de una ruta propia y verificó el ejecutable resultante. El integrador vinculó sus puertos en el anfitrión y agregó la interfaz de cotización.

La publicación usa versión y generación exactas, identidades asignadas por el anfitrión, permisos por región y una instantánea inmutable. La unidad de publicación es el lote validado. Conservar las fuentes y los ELF identificados por contenido permite reproducir qué regiones se integraron. El contrato fijo incluye la interfaz y los efectos observables. El contenido se comprueba mediante B016-A y una prueba de conformidad antes de activar la versión.

Esta decisión permite demostrar composición colaborativa usando el backend estable. La evidencia distingue los cálculos nativos de la coordinación del anfitrión y sirve de referencia para un enlace integrado futuro.
