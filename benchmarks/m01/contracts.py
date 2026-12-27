"""Positive and negative contracts for the M01 experiment."""
from dataclasses import replace

from .codec import EXPLICIT, GEOMETRIC, LINEAR, decode, encode, relocate
from .experiment import corpus


def check():
    _, regions = corpus(2, False)
    dimensions = (12, 3)
    base = ((1, 2, 0, 0, 1, 5, 6), (3, 4, 1, 1, 2, 6, 15))
    for profile in (LINEAR, EXPLICIT, GEOMETRIC):
        assert decode(encode(profile, dimensions, regions)) == base
    for profile in (EXPLICIT, GEOMETRIC):
        moved = relocate(profile, dimensions, regions, {1: (0, 1), 2: (0, 1)})
        assert decode(moved) == base
        assert moved != encode(profile, dimensions, regions)
    assert decode(relocate(EXPLICIT, dimensions, regions, {1: (0, 1)})) == base
    swapped = {2: (4, 0), 4: (-4, 0)}
    assert decode(relocate(EXPLICIT, dimensions, regions, swapped)) == base
    assert decode(encode(GEOMETRIC, dimensions, [
        replace(r, x=r.x + swapped[r.identity][0]) if r.identity in swapped else r
        for r in regions
    ])) != base

    def changed(index, **changes):
        result = regions.copy()
        result[index] = replace(regions[index], **changes)
        return result

    g = encode(GEOMETRIC, dimensions, regions)
    cases = [
        lambda: decode(g[:-1]),
        lambda: decode(g + b"\0"),
        lambda: decode(b"BAD!" + g[4:]),
        lambda: decode(g[:5] + b"\1" + g[6:]),
        lambda: decode(g[:4] + b"\x03" + g[5:]),
        lambda: decode(g[:6] + (513).to_bytes(2, "big") + g[8:]),
        lambda: decode(g[:10] + (257).to_bytes(2, "big") + g[12:]),
        lambda: decode(g[:-1] + b"\1"),
        lambda: decode(encode(GEOMETRIC, dimensions, changed(1, identity=1))),
        lambda: decode(encode(GEOMETRIC, dimensions, changed(1, x=1))),
        lambda: decode(encode(GEOMETRIC, dimensions, changed(1, x=2, y=2))),
        lambda: decode(encode(EXPLICIT, dimensions, changed(0, binding=3))),
        lambda: decode(encode(EXPLICIT, dimensions, changed(0, binding=99))),
        lambda: decode(encode(EXPLICIT, dimensions, changed(0, dependency=3))),
        lambda: decode(encode(EXPLICIT, dimensions, changed(2, dependency=2))),
        lambda: decode(encode(EXPLICIT, dimensions, changed(1, dependency=1))),
        lambda: decode(encode(EXPLICIT, dimensions, changed(0, pixels=b"\0" * 9))),
        lambda: decode(encode(GEOMETRIC, dimensions, changed(0, kind=3))),
        lambda: decode(encode(EXPLICIT, dimensions, changed(1, pixels=b"\xff" * 3))),
        lambda: relocate(GEOMETRIC, dimensions, regions, {1: (0, 1)}),
        lambda: relocate(GEOMETRIC, dimensions, regions, {1: (-1, 0), 2: (-1, 0)}),
        lambda: relocate(GEOMETRIC, dimensions, regions, {1: (12, 0), 2: (12, 0)}),
        lambda: relocate(GEOMETRIC, dimensions, regions, {99: (0, 0)}),
        lambda: relocate(GEOMETRIC, dimensions, regions, swapped),
        lambda: relocate(LINEAR, dimensions, regions, {1: (0, 1)}),
        lambda: decode(encode(LINEAR, dimensions, regions) + b"\0"),
    ]
    for index, invalid in enumerate(cases, 1):
        try:
            invalid()
        except ValueError:
            continue
        raise AssertionError(f"se aceptó el caso inválido {index}")
    assert decode(g) == base
    print(f"M01_CONTRACTS: PASS rejected={len(cases)}")
