"""Authorship of a dispatch-box planner in the existing B016-A RGB profile."""
import argparse
from pathlib import Path

from rgb import Cell, assemble, edit_constant, inspect, region

EXAMPLE = Path(__file__).resolve().parents[2] / "examples" / "m04_despacho"
FILES = {
    "base": "01_base.mrg",
    "reserva": "02_reserva_con_fallo.mrg",
    "despacho": "03_despacho.mrg",
}


def base_cells():
    return (
        Cell("header", "header", (2,)),
        Cell("units_per_order", "input", (0,)),
        Cell("orders", "input", (1,)),
        Cell("units_to_ship", "mul", ("units_per_order", "orders")),
        Cell("box_capacity", "const", (24,)),
        Cell("full_boxes", "div", ("units_to_ship", "box_capacity")),
        Cell("packed_units", "mul", ("full_boxes", "box_capacity")),
        Cell("remaining_units", "sub", ("units_to_ship", "packed_units")),
        Cell("one", "const", (1,)),
        Cell("remainder_bias", "sub", ("box_capacity", "one")),
        Cell("roundable_remainder", "add", ("remaining_units", "remainder_bias")),
        Cell("partial_box", "div", ("roundable_remainder", "box_capacity")),
        Cell("ordinary_boxes", "add", ("full_boxes", "partial_box")),
        Cell("output", "return", ("ordinary_boxes",)),
    )


def symbols(cells):
    return tuple(cell.name for cell in cells)


def base_program():
    return assemble(base_cells())


def reserve_cells(boxes):
    return (
        Cell("reserve_group", "const", (10,)),
        Cell("reserve_round_offset", "const", (10,)),
        Cell("reserve_bias", "sub", ("reserve_group", "reserve_round_offset")),
        Cell("reserve_numerator", "add", (boxes, "reserve_bias")),
        Cell("reserve_boxes", "div", ("reserve_numerator", "reserve_group")),
        Cell("dispatch_boxes", "add", (boxes, "reserve_boxes")),
        Cell("output", "return", ("dispatch_boxes",)),
    )


def extended_program(base):
    original = inspect(base, symbols(base_cells()))
    (boxes,) = original[-1].arguments
    return assemble(original[:-1] + reserve_cells(boxes))


def phase_symbols(phase):
    base = base_cells()
    return symbols(base if phase == "base" else base[:-1] + reserve_cells("ordinary_boxes"))


def corrected_program(expanded):
    return edit_constant(expanded, phase_symbols("reserva"), "reserve_round_offset", 10, 1)


def main():
    parser = argparse.ArgumentParser(description="Inspecciona las celdas RGB del planificador.")
    parser.add_argument("fase", choices=FILES)
    parser.add_argument("--tramo", choices=("todo", "base", "reserva", "salida"), default="todo")
    args = parser.parse_args()
    artifact = (EXAMPLE / FILES[args.fase]).read_bytes()
    matrix = region(artifact)
    cells = inspect(artifact, phase_symbols(args.fase))
    base_end = len(base_cells()) - 1
    output = len(cells) - (1 if args.fase == "base" else 2)
    spans = {
        "todo": range(len(cells)),
        "base": range(base_end),
        "reserva": range(base_end, output),
        "salida": range(output, len(cells)),
    }
    print(f"{args.fase}: {matrix.width} × {matrix.height} celdas RGB888")
    for i in spans[args.tramo]:
        cell = cells[i]
        x, y = matrix.xy(i)
        print(f"({x}, {y}) {cell.name:<24} {cell.operation:<7} {', '.join(map(str, cell.arguments))}")


if __name__ == "__main__":
    main()
