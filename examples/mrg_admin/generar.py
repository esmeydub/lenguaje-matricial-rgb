"""Pack the approved F15 UI and F16 administrative rules into one MRG file."""
import argparse
import json
from pathlib import Path
import sys
from zlib import crc32

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "engine/admin_f16"))
from package import HEADER, MAGIC

LABELS = dict(section="Pedidos", heading="Administración de pedidos", customer="Cliente",
              first="Primer importe (centavos)", second="Segundo importe (centavos)", create="Registrar pedido",
              status="Estado", advance="Avanzar estado", cancel="Cancelar pedido", orders="Pedidos registrados",
              metrics="Resumen", events="Movimientos del pedido", filter="Filtrar por estado")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    ui = (ROOT / "examples/mrg_ui/cotizador.mrg").read_bytes()
    rules = (Path(__file__).parent / "reglas.json").read_bytes()
    labels = json.dumps(LABELS, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    payload = HEADER.pack(MAGIC, len(ui), len(rules), len(labels)) + ui + rules + labels
    with args.output.open("xb") as stream:
        stream.write(payload + crc32(payload).to_bytes(4, "little"))


if __name__ == "__main__":
    main()
