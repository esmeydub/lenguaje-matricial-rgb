"""Autoría reproducible de la región RGB888 tarifa para B016-A perfil 2."""
import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "benchmarks" / "m04_practica"))

from rgb import Cell, assemble, inspect, region


CELLS = (
    Cell("header", "header", (2,)),
    Cell("cajas", "input", (0,)),
    Cell("centavos_por_caja", "input", (1,)),
    Cell("cajas_por_pallet", "const", (40,)),
    Cell("pallets_completos", "div", ("cajas", "cajas_por_pallet")),
    Cell("cajas_en_pallets_completos", "mul", ("pallets_completos", "cajas_por_pallet")),
    Cell("cajas_restantes", "sub", ("cajas", "cajas_en_pallets_completos")),
    Cell("ajuste_de_redondeo", "const", (39,)),
    Cell("resto_ajustado", "add", ("cajas_restantes", "ajuste_de_redondeo")),
    Cell("pallet_parcial", "div", ("resto_ajustado", "cajas_por_pallet")),
    Cell("pallets_iniciados", "add", ("pallets_completos", "pallet_parcial")),
    Cell("centavos_por_pallet", "const", (250,)),
    Cell("centavos_de_manejo", "mul", ("pallets_iniciados", "centavos_por_pallet")),
    Cell("centavos_de_cajas", "mul", ("cajas", "centavos_por_caja")),
    Cell("centavos_totales", "add", ("centavos_de_manejo", "centavos_de_cajas")),
    Cell("salida", "return", ("centavos_totales",)),
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--emitir", type=Path, metavar="ARCHIVO")
    group.add_argument("--inspeccionar", type=Path, metavar="ARCHIVO")
    args = parser.parse_args()
    if args.emitir:
        with args.emitir.open("xb") as output:
            output.write(assemble(CELLS, width=4))
        return

    artifact = args.inspeccionar.read_bytes()
    matrix = region(artifact)
    print(f"{matrix.width} × {matrix.height} celdas RGB888")
    for i, cell in enumerate(inspect(artifact, (cell.name for cell in CELLS))):
        x, y = matrix.xy(i)
        print(f"({x}, {y}) {cell.name:<28} {cell.operation:<7} {', '.join(map(str, cell.arguments))}")


if __name__ == "__main__":
    main()
