# Cotizador de escritorio MRG

[cotizador.mrg](cotizador.mrg) reúne en un archivo la navegación, los rótulos y el catálogo que se fusionó en fase 14. **Cotizar** recibe dos importes enteros en centavos. **Historial** muestra la tabla de la sesión y una gráfica de las últimas cinco cotizaciones. Con 100 y 200, el total es **339 centavos**.

Desde la raíz del proyecto, en una sesión gráfica Linux con Python 3, PyGObject y GTK 3:

```bash
engine/ui_demo/mrg-ui examples/mrg_ui/cotizador.mrg
```

Las pruebas de ventana usan Xvfb. El modo sin pantalla comprueba fuente, cálculo y estado:

```bash
bash tests/ui_f15_verify.sh
bash tests/ui_f15_verify.sh --headless
```

![Vista de la ventana GTK con el historial y la gráfica](historial.png)
