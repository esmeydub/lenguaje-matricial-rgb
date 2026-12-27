"""Typed regions and the shared semantics of the M01 profiles."""
from dataclasses import dataclass

CODE, DATA = 1, 2


@dataclass(frozen=True)
class Region:
    identity: int
    kind: int
    x: int
    y: int
    binding: int
    dependency: int
    pixels: bytes


def require(condition, message):
    if not condition:
        raise ValueError(message)


def width(kind):
    require(kind in (CODE, DATA), "tipo de región inválido")
    return 3 if kind == CODE else 1


def evaluate(regions, geometric_bindings=None):
    graph, outputs = [], {}
    for r in regions.values():
        if r.kind == DATA:
            require(not r.binding and not r.dependency, "arista desde un dato")
            continue
        binding = r.binding
        if geometric_bindings is not None:
            binding = geometric_bindings.get((r.x + width(CODE), r.y), 0)
        data = regions.get(binding)
        require(data is not None and data.kind == DATA, "dato ausente o de tipo incompatible")
        require(not r.dependency or r.dependency in outputs, "dependencia cruzada inválida")
        # Subconjunto de B007 C2: Const8(a), Const8(b), Add(0, 1).
        op1, a, pad1, op2, b, pad2, op3, d1, d2 = r.pixels
        require((op1, pad1, op2, pad2, op3, d1, d2) == (1, 0, 1, 0, 2, 2, 1),
                "subexpresión RGB inválida")
        data_value = int.from_bytes(data.pixels, "big")
        result = a + b + data_value + outputs.get(r.dependency, 0)
        require(result <= 0xffffff, "resultado fuera de U24")
        outputs[r.identity] = result
        graph.append((r.identity, binding, r.dependency, a, b, data_value, result))
    require(graph, "falta código")
    return tuple(graph)

