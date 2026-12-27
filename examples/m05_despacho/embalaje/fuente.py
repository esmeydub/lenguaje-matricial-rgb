"""Autoría de la región RGB888 de embalaje mediante símbolos locales."""
import argparse
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(root / "benchmarks" / "m04_practica"))

from rgb import Cell, assemble, inspect, region

CELLS = (
    Cell("header", "header", (2,)),
    Cell("unidades_totales", "input", (0,)),
    Cell("capacidad_caja", "input", (1,)),
    Cell("cajas_llenas", "div", ("unidades_totales", "capacidad_caja")),
    Cell("unidades_en_cajas_llenas", "mul", ("cajas_llenas", "capacidad_caja")),
    Cell("unidades_restantes", "sub", ("unidades_totales", "unidades_en_cajas_llenas")),
    Cell("uno", "const", (1,)),
    Cell("sesgo_residuo", "sub", ("capacidad_caja", "uno")),
    Cell("residuo_con_sesgo", "add", ("unidades_restantes", "sesgo_residuo")),
    Cell("caja_parcial", "div", ("residuo_con_sesgo", "capacidad_caja")),
    Cell("cajas", "add", ("cajas_llenas", "caja_parcial")),
    Cell("salida", "return", ("cajas",)),
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    operations = parser.add_subparsers(dest="operation", required=True)
    operations.add_parser("emitir").add_argument("destino", type=Path)
    operations.add_parser("inspeccionar").add_argument("fuente", type=Path)
    args = parser.parse_args()
    if args.operation == "emitir":
        with args.destino.open("xb") as output:
            output.write(assemble(CELLS))
        return
    data = args.fuente.read_bytes()
    matrix = region(data)
    for index, cell in enumerate(inspect(data, (cell.name for cell in CELLS))):
        x, y = matrix.xy(index)
        arguments = " ".join(map(str, cell.arguments))
        print(f"({x}, {y}) {cell.name:<26} {cell.operation:<6} {arguments}")


if __name__ == "__main__":
    main()
