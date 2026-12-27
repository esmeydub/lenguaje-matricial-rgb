# Administración de pedidos MRG

[sistema.mrg](sistema.mrg) reutiliza las pantallas del cotizador. La pestaña **Pedidos** permite registrar pedidos, filtrar por estado, consultar movimientos, confirmar, completar o cancelar. El resumen muestra las cantidades por estado y el total completado.

Desde la raíz del proyecto, en una sesión gráfica Linux con Python del sistema, GTK 3 y PyGObject:

```bash
engine/admin_f16/mrg-admin examples/mrg_admin/sistema.mrg --db "$HOME/pedidos-mrg.sqlite"
```

Al volver a abrir la aplicación con la misma ruta, los pedidos y los movimientos permanecen disponibles. El archivo de la base se crea en el primer uso.

```bash
bash tests/admin_f16_verify.sh
bash tests/admin_f16_verify.sh --headless
python3 -B benchmarks/admin_f16/measure.py
```

![Ventana de administración de pedidos](pedidos.png)
