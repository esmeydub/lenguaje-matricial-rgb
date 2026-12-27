"""Independent reader for the MRGE0001 wire records."""
from dataclasses import dataclass
from struct import Struct
from zlib import crc32

from .elf import Invalid, bounded, require

HEADER = Struct("<8s4H")
MAX_FILE = HEADER.size + 3 * 8192 * 64 + 4


@dataclass(frozen=True)
class Block:
    params: tuple
    output: int
    steps: tuple


@dataclass(frozen=True)
class Function:
    module: int
    public: int
    mode: int
    length: int
    body: Block


@dataclass(frozen=True)
class Source:
    entry: int
    functions: tuple


class Reader:
    def __init__(self, words):
        self.words = iter(words)
        self.steps = 0

    def take(self):
        try:
            return next(self.words)
        except StopIteration as error:
            raise Invalid("truncated RGB record") from error

    def count(self, maximum):
        count = self.take()
        require(count <= maximum, "RGB record count")
        return count

    def several(self, count):
        return tuple(self.take() for _ in range(count))

    def arm(self, depth):
        return self.several(self.count(16)), self.block(depth + 1)

    def block(self, depth):
        require(depth <= 16, "RGB nesting")
        params = self.several(self.count(16))
        require(all(p <= 1 for p in params), "RGB scalar type")
        output = self.take()
        return Block(params, output, tuple(self.step(depth) for _ in range(self.count(4096))))

    def step(self, depth):
        self.steps += 1
        require(self.steps <= 4096, "RGB analysis limit")
        op = self.take()
        if op == 0:
            args = self.several(self.count(16))
            types = self.several(self.count(16))
            require(all(t <= 1 for t in types), "RGB expression types")
            output = self.take()
            nodes = []
            for _ in range(self.count(1024)):
                kind, tag = self.several(2)
                require(kind <= 1 and tag <= 8, "RGB node")
                nodes.append((kind, tag, *self.several((1, 1, 2, 2, 2, 2, 2, 2, 3)[tag])))
            require(output < len(nodes), "RGB expression output")
            return op, args, types, output, tuple(nodes)
        if op == 1:
            target, a, b, mode = self.several(4)
            require(mode <= 2, "RGB transfer")
            return op, target, a, b, mode, self.take() if mode else None
        if op == 2:
            return op, self.take(), self.arm(depth), self.arm(depth)
        if op == 3:
            return op, self.count(4096), self.take(), self.arm(depth)
        require(4 <= op <= 10, "RGB opcode")
        return op, *self.several((3, 3, 1, 2, 1, 2, 3)[op - 4])


def read(path):
    data = bounded(path, MAX_FILE)
    require(len(data) >= HEADER.size + 7, "RGB header")
    magic, width, height, entry, reserved = HEADER.unpack_from(data)
    require(magic == b"MRGE0001" and reserved == 0 and 1 <= width <= 8192
            and 1 <= height <= 64 and entry < height
            and len(data) == HEADER.size + 3 * width * height + 4, "RGB geometry")
    require(crc32(data[:-4]) == int.from_bytes(data[-4:], "little"), "RGB CRC32")
    functions = []
    max_used = 0
    for y in range(height):
        start = HEADER.size + 3 * width * y
        row = data[start:start + 3 * width]
        used = int.from_bytes(row[:3], "big")
        require(0 < used < width and not any(row[3 * (used + 1):]), "RGB row")
        max_used = max(max_used, used)
        decoder = Reader(int.from_bytes(row[i:i + 3], "big") for i in range(3, 3 * (used + 1), 3))
        module, public, mode, length = decoder.several(4)
        require(module <= 255 and public <= 1 and mode <= 3 and
                ((mode == 0 and length == 0) or (mode != 0 and 1 <= length <= 255)), "RGB function")
        functions.append(Function(module, public, mode, length, decoder.block(1)))
        require(next(decoder.words, None) is None, "RGB row tail")
    require(max_used + 1 == width and functions[entry].public == 1 and functions[entry].mode == 0,
            "RGB entry")
    return Source(entry, tuple(functions))
