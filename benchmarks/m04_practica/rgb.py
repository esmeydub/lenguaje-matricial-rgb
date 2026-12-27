"""A restricted editor for the existing B016-A RGB profile 2."""
from dataclasses import dataclass
from struct import Struct, pack, unpack
from zlib import crc32

CONTAINER = Struct("<8s7I")
MATRIX = Struct("<8sQQ")
PROLOGUE = bytes((0, 2, 0))
OPS = {"add": 2, "mul": 3, "sub": 5, "div": 6}
NAMES = {opcode: name for name, opcode in OPS.items()}


@dataclass(frozen=True)
class Cell:
    name: str
    operation: str
    arguments: tuple[str | int, ...]


@dataclass(frozen=True)
class Region:
    artifact: bytes
    width: int
    height: int
    offset: int

    def xy(self, index):
        return index % self.width, index // self.width


def require(condition, message):
    if not condition:
        raise ValueError(message)


def seal(data):
    return data + pack("<I", crc32(data))


def assemble(cells, width=2):
    """Write the RGB cells directly using B016-A relative pixel references."""
    require(0 < width <= 256 and 4 <= len(cells) <= 256 and len(cells) % width == 0,
            "invalid rectangular profile")
    require(cells[0] == Cell("header", "header", (2,)), "invalid header")
    require(cells[1].operation == "input" and cells[1].arguments == (0,)
            and cells[2].operation == "input" and cells[2].arguments == (1,), "invalid input ports")
    require(cells[-1].operation == "return" and all(cell.operation != "return" for cell in cells[:-1]),
            "invalid return pixel")
    pixels, seen = bytearray(PROLOGUE), {}
    for i, cell in enumerate(cells[1:], start=1):
        require(cell.name not in seen and cell.name != "header", f"duplicate {cell.name}")

        def distance(name):
            require(name in seen, f"unknown or forward symbol: {name}")
            return i - seen[name]

        if cell.operation == "input" and i in (1, 2):
            encoded = (4, cell.arguments[0], 0)
        elif cell.operation == "const":
            (value,) = cell.arguments
            require(type(value) is int and 0 <= value <= 65535, "constant outside U16")
            encoded = (1, value >> 8, value & 255)
        elif cell.operation == "return":
            encoded = (7, distance(cell.arguments[0]), 0)
        else:
            require(cell.operation in OPS, f"unsupported operation {cell.operation}")
            left, right = cell.arguments
            encoded = (OPS[cell.operation], distance(left), distance(right))
        pixels.extend(encoded)
        seen[cell.name] = i
    height = len(cells) // width
    payload = MATRIX.pack(b"LMRGB001", width, height) + pixels
    return seal(CONTAINER.pack(b"MRG00001", 2, 1, 0, 0, width, height, len(payload)) + payload)


def region(artifact):
    offset = CONTAINER.size + MATRIX.size
    require(len(artifact) >= offset + 12 + 4, "truncated container")
    require(crc32(artifact[:-4]) == unpack("<I", artifact[-4:])[0], "bad CRC32")
    magic, profile, identity, x, y, width, height, size = CONTAINER.unpack_from(artifact)
    require((magic, profile, identity, x, y) == (b"MRG00001", 2, 1, 0, 0), "unsupported region")
    require(MATRIX.unpack_from(artifact, CONTAINER.size) == (b"LMRGB001", width, height),
            "matrix mismatch")
    require(0 < width * height <= 256 and len(artifact) == CONTAINER.size + size + 4
            and len(artifact) == offset + width * height * 3 + 4, "invalid matrix length")
    return Region(artifact, width, height, offset)


def inspect(artifact, symbols):
    matrix = region(artifact)
    names = tuple(symbols)
    require(len(names) == matrix.width * matrix.height and len(set(names)) == len(names),
            "invalid symbol map")
    array = artifact[matrix.offset:-4]
    result = []
    for i, name in enumerate(names):
        op, a, b = array[i * 3:i * 3 + 3]

        def label(distance):
            require(0 < distance < i, "invalid relative reference")
            return names[i - distance]

        if i == 0 and (op, a, b) == (0, 2, 0):
            cell = Cell(name, "header", (2,))
        elif i in (1, 2) and (op, a, b) == (4, i - 1, 0):
            cell = Cell(name, "input", (a,))
        elif i > 2 and op == 1:
            cell = Cell(name, "const", (a * 256 + b,))
        elif i > 2 and op in NAMES:
            cell = Cell(name, NAMES[op], (label(a), label(b)))
        elif i > 2 and op == 7 and b == 0 and i == len(names) - 1:
            cell = Cell(name, "return", (label(a),))
        else:
            raise ValueError(f"unrecognized pixel {matrix.xy(i)}")
        result.append(cell)
    require(result[-1].operation == "return", "missing return")
    return tuple(result)


def edit_constant(artifact, symbols, name, expected, replacement):
    """Prepare a localized patch, with a precondition on the previous value."""
    cells = inspect(artifact, symbols)
    index = next((i for i, cell in enumerate(cells) if cell.name == name), None)
    require(index is not None and cells[index] == Cell(name, "const", (expected,)),
            f"stale or invalid target: {name}")
    require(type(replacement) is int and 0 <= replacement <= 65535, "constant outside U16")
    matrix = region(artifact)
    offset = matrix.offset + index * 3
    data = artifact[:-4]
    result = seal(data[:offset] + bytes((1, replacement >> 8, replacement & 255)) + data[offset + 3:])
    inspect(result, symbols)
    return result
