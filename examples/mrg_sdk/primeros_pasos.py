"""Run MRG's audited dispatch, vector reduction and component examples."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "sdk"))

from mrg_sdk import Client, read_reduction, write_u32

client = Client()
programs = ROOT / "examples"

value, status = client.evaluate_cpu(programs / "mrg_h4e/despacho.mrg", 264, 24, 100)
assert (value, status) == (13, 0)
print(f"Despacho: {value} cajas")

with TemporaryDirectory(prefix="mrg-example-") as folder:
    data, result = (Path(folder) / name for name in ("entrada.u32", "total.bin"))
    write_u32(data, [10, 20, 30])
    client.run_data(programs / "mrg_gpu/reducir_suma.mrg", [data], result, backend="auto")
    amount, status = read_reduction(result)
    assert (amount, status) == (60, 0)
    print(f"Reducción: {amount}")

result = client.run_component(programs / "mrg_component_collaboration/fusionado.json",
                              "pedidos/total", [100, 200], fuel=20,
                              grants=("invoke:pedidos/total", "invoke:tarifas/cotizar",
                                      "read:tarifas/recargo"))
assert result["values"] == [339]
print(f"Cotización: {result['values'][0]} centavos")
