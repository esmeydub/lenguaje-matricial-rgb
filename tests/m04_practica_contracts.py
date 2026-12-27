"""Exercise shipped B016-A artifacts with an independent packing oracle."""
import argparse
from pathlib import Path
from random import Random
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "benchmarks" / "m04_practica"))

from program import (
    EXAMPLE, FILES, base_program, corrected_program, extended_program, phase_symbols,
)
from rgb import edit_constant, inspect, region

MAX = (1 << 24) - 1


def fail(action, expected):
    try:
        action()
    except ValueError as error:
        assert expected in str(error), error
    else:
        raise AssertionError(f"se aceptó {expected}")


def verify_sources():
    base, draft, fixed = ((EXAMPLE / name).read_bytes() for name in FILES.values())
    assert base == base_program()
    assert draft == extended_program(base)
    assert fixed == corrected_program(draft)
    assert (region(base).width, region(base).height) == (2, 7)
    assert (region(fixed).width, region(fixed).height) == (2, 10)

    before = inspect(base, phase_symbols("base"))
    expanded = inspect(draft, phase_symbols("reserva"))
    after = inspect(fixed, phase_symbols("despacho"))
    assert before[:-1] == expanded[:13] == after[:13]
    index = next(i for i, cell in enumerate(after) if cell.name == "reserve_round_offset")
    assert region(fixed).xy(index) == (0, 7) and len(expanded) == len(after) == 20
    assert expanded[index].arguments == (10,) and after[index].arguments == (1,)
    assert [i for i, (old, new) in enumerate(zip(expanded, after)) if old != new] == [index]
    offset = region(fixed).offset + index * 3 + 2
    assert [i for i, (old, new) in enumerate(zip(draft[:-4], fixed[:-4])) if old != new] == [offset]
    assert sum(a != b for a, b in zip(draft[-4:], fixed[-4:])) == 4
    assert len(draft) == len(fixed)

    names = phase_symbols("despacho")
    fail(lambda: edit_constant(fixed, names, "reserve_round_offset", 10, 1), "stale")
    fail(lambda: edit_constant(draft, names, "ordinary_boxes", 10, 1), "invalid")
    damaged = bytes([draft[0] ^ 1]) + draft[1:]
    fail(lambda: edit_constant(damaged, names, "reserve_round_offset", 10, 1), "CRC32")


def packed_input(left, right):
    return left.to_bytes(3, "little") + right.to_bytes(3, "little")


def native(executable, data):
    try:
        return subprocess.run([executable], input=data, capture_output=True, timeout=3, check=False)
    except OSError as error:
        raise AssertionError(f"no se pudo ejecutar {executable}") from error


def observe(executable, left, right, expected):
    result = native(executable, packed_input(left, right))
    if expected is None:
        assert result.returncode == 2 and not result.stdout, (left, right, result)
    else:
        assert result.returncode == 0 and result.stdout == expected.to_bytes(3, "little"), (
            left, right, expected, int.from_bytes(result.stdout, "little"), result.returncode,
        )


def boxes(left, right):
    # The independent oracle uses arbitrary-precision Python and divmod.
    units = left * right
    if units > MAX:
        return None
    full, partial = divmod(units, 24)
    return full + int(partial != 0)


def expected_dispatch(ordinary):
    return ordinary + (-(-ordinary // 10))


def verify_native(binaries):
    base, draft, fixed = binaries
    rng = Random(404)
    cases = {(quantity, orders) for quantity in (0, 1, 23, 24, 25, MAX)
             for orders in (0, 1, 2, 9, 10, 11, 19, 20, 21, MAX)}
    cases.update({(rng.randint(0, MAX), rng.randint(0, 100)) for _ in range(72)})
    cases.update({(rng.randint(1, 1000), rng.randint(1, 1000)) for _ in range(72)})
    cases.update({(1, MAX), (1, MAX - 1), (4095, 4097), (4096, 4096)})

    for left, right in sorted(cases):
        ordinary = boxes(left, right)
        observe(base, left, right, ordinary)
        if ordinary is None:
            observe(draft, left, right, None)
            observe(fixed, left, right, None)
        else:
            observe(draft, left, right, ordinary + ordinary // 10)
            observe(fixed, left, right, expected_dispatch(ordinary))

    for exe in binaries:
        result = native(exe, b"\x01\x00\x00")
        assert result.returncode == 1 and not result.stdout, result
    observe(draft, 24, 10, 11)
    observe(draft, 24, 11, 12)
    assert expected_dispatch(boxes(24, 11)) == 13
    observe(fixed, 24, 11, 13)
    print(f"M04_PRACTICA_NATIVE: PASS casos_por_version={len(cases)} "
          "regresion=11_cajas_borrador_12_corregido_13")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("elf", type=Path, nargs=3)
    args = parser.parse_args()
    verify_sources()
    print("M04_PRACTICA_RGB: PASS regiones=2x7,2x10,2x10 prefijo_intacto=13 "
          "correccion=celdas_1_bytes_datos_1_crc_4")
    verify_native(args.elf)
