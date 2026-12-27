# Cotizador por componentes

El [catálogo](cotizador.json) define dos módulos. `pedidos/total` llama dos veces a `tarifas/cotizar` mediante el alias `importe`. Cada llamada reutiliza el mismo cuerpo y el mismo recurso privado de recargo. El ejecutor conserva los argumentos y resultados de cada instancia.

```bash
engine/components/mrg-components examples/mrg_components/cotizador.json inspect
engine/components/mrg-components examples/mrg_components/cotizador.json run pedidos/total 100 200 \
  --fuel 9 --grant invoke:pedidos/total --grant invoke:tarifas/cotizar \
  --grant invoke:tarifas/cotizar/aplicar --grant read:tarifas/cotizar/recargo
bash tests/components_f12_verify.sh
```

El resultado es 314. La prueba cambia el recargo de 7 a 9 y obtiene 318 en la versión nueva. La versión anterior sigue dando 314. Después sustituye el cuerpo de un componente sin cambiar su contrato y verifica el resultado, los conflictos y los permisos.
