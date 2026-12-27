"""Author the RGB scenes and pack the approved F14 catalog."""
from pathlib import Path
import argparse
import json
import sys
from zlib import crc32

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "engine/ui_demo"))
from bundle import HEADER, MAGIC, WIDTH, HEIGHT

COLORS = (
    ((1, 0, 0), (2, 0, 3), (2, 1, 4), (3, 1, 5)),
    ((1, 1, 1), (2, 0, 6), (2, 1, 7), (4, 0, 8), (4, 1, 9), (5, 0, 10), (3, 2, 11)),
    ((1, 2, 2), (2, 0, 12), (2, 1, 13), (6, 0, 14), (7, 0, 15), (3, 1, 5)),
)
LABELS = (
    "Inicio", "Cotizar", "Historial", "Cotizador de pedidos",
    "Calcula el total de dos pedidos con el recargo y el cargo de manejo del catálogo MRG.",
    "Nueva cotización", "Nueva cotización", "Ingresa dos importes enteros en centavos.",
    "Primer importe", "Segundo importe", "Calcular total", "Ver historial",
    "Historial de cotizaciones", "Consulta los resultados de esta sesión.",
    "Cotizaciones guardadas", "Últimas cinco cotizaciones",
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    pixels = b"".join(bytes(x for rgb in row for x in rgb) + bytes(3 * (WIDTH - len(row))) for row in COLORS)
    labels = json.dumps(LABELS, ensure_ascii=False, separators=(",", ":")).encode()
    catalog = (ROOT / "examples/mrg_component_collaboration/fusionado.json").read_bytes()
    payload = HEADER.pack(MAGIC, WIDTH, HEIGHT, len(labels), len(catalog)) + pixels + labels + catalog
    with args.output.open("xb") as stream:
        stream.write(payload + crc32(payload).to_bytes(4, "little"))


if __name__ == "__main__":
    main()
