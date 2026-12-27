"""Compose native packing and pricing in a small quote interface."""
import argparse
import json
from pathlib import Path

from .contracts import EXPECTED, PACK, RATE, Rejected, check_link
from .native import NativeToolchain
from .workspace import Proposal, Submission, Workspace

ROOT = Path(__file__).resolve().parents[2]
DEMO = ROOT / "examples" / "m05_despacho"
EDITORS = {"region_embalaje": frozenset(("embalaje",)), "region_tarifa": frozenset(("tarifa",))}
PUBLISHER = "integrador"
QUOTE_GRANTS = frozenset(("embalaje", "tarifa"))


def initial_submissions():
    return tuple(
        Submission(actor, Proposal(name, 0, 0, EXPECTED[name], (DEMO / name / "programa.mrg").read_bytes()))
        for actor, scope in EDITORS.items() for name in sorted(scope)
    )


def quote(toolchain, release, units, capacity, cents_per_box, grants):
    if type(grants) is not frozenset or not QUOTE_GRANTS <= grants:
        raise Rejected("invoke_authority")
    check_link({name: item.contract for name, item in release.regions.items()})
    PACK.inputs[0].check(units)
    PACK.inputs[1].check(capacity)
    RATE.inputs[1].check(cents_per_box)
    boxes = toolchain.invoke("embalaje", release.regions["embalaje"].elf, units, capacity)
    RATE.inputs[0].check(boxes)
    total = toolchain.invoke("tarifa", release.regions["tarifa"].elf, boxes, cents_per_box)
    return dict(unidades=units, capacidad=capacity, cajas=boxes,
                centavos_por_caja=cents_per_box, total_centavos=total)


def main():
    parser = argparse.ArgumentParser(description="Cotiza embalaje y manejo mediante dos regiones nativas MRG.")
    parser.add_argument("--compiler", required=True)
    parser.add_argument("unidades", type=int)
    parser.add_argument("capacidad", type=int)
    parser.add_argument("centavos_por_caja", type=int)
    args = parser.parse_args()
    try:
        toolchain = NativeToolchain(args.compiler)
        workspace = Workspace(toolchain, EDITORS, (PUBLISHER,))
        release = workspace.publish(PUBLISHER, initial_submissions())
        output = quote(toolchain, release, args.unidades, args.capacidad, args.centavos_por_caja, QUOTE_GRANTS)
    except Rejected as error:
        parser.exit(1, f"cotización rechazada: {error}\n")
    print(json.dumps(output, sort_keys=True))


if __name__ == "__main__":
    main()
