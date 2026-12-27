# Constructor de componentes para IA

Lee un contrato de tarea y un catálogo de fase 12. Acepta una propuesta por stdin y emite el catálogo F12 validado por stdout. Escribe el diagnóstico, las reparaciones aplicadas y la versión por stderr.

```bash
engine/component_authoring/mrg-author schema examples/mrg_component_authoring/extra/task.json
engine/component_authoring/mrg-author build examples/mrg_component_authoring/extra/task.json \
  examples/mrg_components/cotizador.json --mode structured --repair \
  < examples/mrg_component_authoring/extra/structured.json
bash tests/component_authoring_f13_verify.sh
python3 -B benchmarks/f13/compare.py
```

El comparador reproduce las propuestas archivadas. Para una nueva campaña puede recibir `--provider RUTA --model ID --record RUTA_NUEVA`. Reusa el protocolo de adaptador de M04. Por par usa el mismo modelo, semilla, temperatura y presupuesto de 1.024 tokens. La ruta estructurada entrega el esquema al adaptador. La textual entrega una instrucción de sintaxis y usa `response_schema: null`. El adaptador debe aplicar las capacidades de su proveedor y devolver las métricas disponibles. Se permite un segundo intento con el diagnóstico.
