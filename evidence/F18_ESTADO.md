# Fase 18 — Versión experimental 0.1.0-experimental.1

**PASS local.** Se preparó el corte de R2 con [documentación de entrega](../release/0.1.0-experimental.1/README.md), [SDK](../release/0.1.0-experimental.1/SDK.md), [matriz de compatibilidad](../release/0.1.0-experimental.1/COMPATIBILIDAD.md) y [metadatos de versión](../release/0.1.0-experimental.1/release.json).

| Verificación | Resultado |
|---|---|
| SDK y CLI | Siete perfiles identificados, integración desde otro directorio, codecs u32, salida nueva y errores de perfil comprobados. |
| CPU | Compilación auditada y resultado de despacho 13 para las entradas 264 y 24. |
| Datos y Vulkan | Suma, reducción y producto con selector CPU. Tres perfiles verificados también en llvmpipe, RTX 2000 Ada y Radeon 780M. |
| Componentes | Inspección del catálogo, permiso de invocación, resultado 339 y construcción de un componente mediante la API. |
| Escritorio | Enrutamiento desde el SDK. Regresiones GTK de cotización y administración en Xvfb, incluida persistencia de pedidos. |
| Reproducción | Copia temporal de fuentes y mediciones de calibración, fuera del árbol de trabajo. Repite el SDK y el ejemplo con valores 13, 60 y 339. |

El SDK se ejecuta desde el árbol fuente y las herramientas de perfil construyen sus candidatos en temporales. La matriz habla de entornos probados. La frontera de confianza y los límites están documentados en [F17](F17_AUDITORIA.md). Este corte quedó preparado localmente para distribución experimental.

```bash
bash tests/sdk_f18_verify.sh
bash tests/sdk_f18_clean.sh
bash tests/sdk_f18_verify.sh --backend software
bash tests/sdk_f18_verify.sh --backend discrete
bash tests/sdk_f18_verify.sh --backend integrated
bash tests/ui_f15_verify.sh
bash tests/admin_f16_verify.sh
bash tests/verify.sh
```

[Manifiesto de la entrega](F18_MANIFEST.sha256). Se comprobaron los hashes de los 660 archivos preexistentes.
