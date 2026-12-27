# MRG 0.1.0-experimental.1

Primera versión experimental preparada en el árbol del proyecto. MRG permite a una IA existente escribir programas y componentes por estructura, validarlos y ejecutarlos en los perfiles de laboratorio construidos hasta R2. Este corte versiona siete formatos y ofrece una entrada común mediante `sdk/mrg` y el módulo Python `mrg_sdk`.

## Primeros pasos

En Linux x86-64, abre una terminal en la raíz del proyecto:

```bash
sdk/mrg --version
sdk/mrg verify-tree
python3 -B examples/mrg_sdk/primeros_pasos.py
```

El ejemplo compila y verifica el programa de despacho, reduce un vector y ejecuta el componente de cotización. Los resultados esperados son **13 cajas**, **60** y **339 centavos**. El SDK se usa desde el árbol fuente y necesita las herramientas descritas en la [matriz de compatibilidad](COMPATIBILIDAD.md).

```bash
sdk/mrg eval examples/mrg_h4e/despacho.mrg 264 24 --fuel 100
sdk/mrg open examples/mrg_ui/cotizador.mrg
sdk/mrg open examples/mrg_admin/sistema.mrg --db "$HOME/pedidos-mrg.sqlite"
```

Las dos últimas órdenes requieren una sesión gráfica. El sistema administrativo conserva pedidos y movimientos en el archivo indicado.

## Qué incluye este corte

- Compilación MRGE0001 a ELF Linux x86-64, con auditoría del candidato y optimización de lectura invariante.
- Suma vectorial U24, reducción U64 y producto matricial entero mediante CPU o Vulkan, con selección calibrada cuando se usa automático.
- Catálogos F12, constructor de autoría F13 y ejemplo de fusión verificada F14.
- Cotizador y sistema administrativo local en GTK, con SQLite para pedidos.
- SDK, contratos de ABI, ejemplos, pruebas sin red y evidencia de auditoría.

La [guía del SDK](SDK.md) define la superficie pública de esta versión. El [informe de auditoría](../../evidence/F17_AUDITORIA.md) registra las garantías y los límites. La ejecución nativa presupone herramientas confiables y el costo GPU depende del controlador y del perfil. Los perfiles de escritorio requieren su anfitrión GTK. La aplicación administrativa es para un operador local.

La preparación queda en el proyecto. El corte no recibió licencia nueva ni se publicó en un registro o servidor.
