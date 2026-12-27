# Modelo inicial de amenazas
Activos: integridad de programa, memoria, permisos, recursos y cadena de compilación.
Adversarios: archivo hostil, agente sin autorización, dependencia comprometida.

| Amenaza | Control objetivo | Evidencia futura |
|---|---|---|
| Tamaños forjados | Aritmética comprobada | Corpus de límites |
| Referencias inválidas | Tipos y límites | Pruebas negativas |
| Carreras y vida inválida | Propiedad y préstamos | Pruebas de rechazo |
| Agotamiento | Presupuestos explícitos | Pruebas de cuotas |
| Manipulación | Hash y autenticación según política | Alteración y firmas |
| Escalada IA | Capacidades externas al agente | Pruebas de permisos |
| Compilador comprometido | Base de confianza y auditoría | Revisión y pruebas diferenciales |

Estado: propuesta; controles aún no implementados. No se promete protección absoluta frente a kernel o drivers comprometidos.
