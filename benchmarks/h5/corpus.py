"""Seeded dynamic inputs and additional MRGE0001 programs."""
from random import Random
from struct import pack
from zlib import crc32

from h4e.reference import U24

SEED = 160500
MATCHED = dict(add="add", dispatch="dispatch", flow="entry-3", transfer="entry-4", loop="entry-7")


def differential_vectors(name):
    rng = Random(f"{SEED}:{name}")
    for a in (0, 1, 3, 4, U24 - 2, U24 - 1, U24, U24 + 1):
        for b in (0, 1, 3, 4, 23, 24, 254, 255, U24 + 1):
            for fuel in (0, 4, 5, 12, 13, 32, 16386, 16387, 1000001):
                yield a, b, fuel
    for _ in range(512):
        a = rng.choice((rng.randrange(U24 + 1), rng.randrange(8), U24 - rng.randrange(8)))
        b = rng.choice((rng.randrange(U24 + 1), rng.randrange(8), rng.randrange(256)))
        fuel = rng.choice((rng.randrange(48), rng.randrange(16370, 16410), 1000000))
        yield a, b, fuel


def measured_vectors(kernel, mix, count):
    rng = Random(f"{SEED}:timing:{kernel}:{mix}:{count}")
    for i in range(count):
        a = rng.randrange(U24 // 2 + 1)
        if kernel == "add":
            b = rng.randrange(U24 // 2 + 1)
        elif kernel == "dispatch":
            b = rng.randrange(2, 256)
        elif kernel == "loop":
            a = rng.randrange(U24 + 1)
            b = rng.randrange(4)
        else:
            if i % 3 == 0:
                a = rng.randrange(5)
            b = rng.randrange(4) if kernel == "flow" else rng.randrange(1, 4)
        fuel = 17000 + rng.randrange(1000) if kernel == "loop" else 50 + rng.randrange(90)
        if mix == "mixed" and i % 3 == 0:
            a = rng.choice((a, U24, U24 - 1, U24 + 1))
            b = rng.choice((0, 1, 3, 4, 255, U24))
            fuel = rng.choice((fuel, 0, 4, 5, 12, 13, 16386, 16387))
        yield a, b, fuel


def region_words(handle_slot, generation):
    return (handle_slot << 16) | generation


def block(params, result, steps):
    return [len(params), *params, result, len(steps), *(w for step in steps for w in step)]


def expr(refs, nodes, output):
    return [0, len(refs), *refs, len(refs), *([0] * len(refs)), output, len(nodes),
            *(w for node in nodes for w in node)]


def nested_program(length, rounds, pivot):
    """Independent RGB authoring using the public MRGE record specification."""
    owner, loan = region_words(0, 1), region_words(0, 1)
    # The callee reads its imported loan at the supplied index.
    callee = [1, 0, 1, length, *block([0, 0], 2, [[9, 0, 1]])]
    # Condition discovered from a dynamic input and a distinct U24 literal.
    predicate = expr([0], [[0, 0, 0], [0, 1, pivot], [1, 6, 0, 1]], 2)
    yes = [2, 0, 1, *block([0, 0], 0, [[10, loan, 1, 0]])]
    no = [2, 0, 1, *block([0, 0], 0, [])]
    captures = [1, 1, *block([0, 0], 2, [[9, loan, 1]])]
    root = [1, 1, 0, 0, *block([0, 0], 5, [
        [4, owner, length, 0],
        [5, owner, loan, 1],
        predicate,
        [2, 2, *yes, *no],
        [3, rounds, 3, *captures],
        [6, loan],
        [5, owner, region_words(0, 2), 0],
        [1, 0, 4, 1, 1, region_words(0, 2)],
        [6, region_words(0, 2)],
        [8, owner],
    ])]
    width = max(len(callee), len(root)) + 1
    data = bytearray(pack("<8s4H", b"MRGE0001", width, 2, 1, 0))
    for row in (callee, root):
        words = [len(row), *row, *([0] * (width - 1 - len(row)))]
        data.extend(b"".join(word.to_bytes(3, "big") for word in words))
    return data + pack("<I", crc32(data))


def generated(path):
    generator = Random(SEED)
    for i in range(24):
        length = generator.choice((1, 2, 4, 17, 128, 255))
        rounds = generator.choice((0, 1, 2, 3, 17, 4096))
        pivot = generator.randrange(1, U24)
        name = f"generated-{i:02}.mrg"
        (path / name).write_bytes(nested_program(length, rounds, pivot))
        yield name, length, rounds, pivot


def generated_vectors(name, length, rounds, pivot):
    for a in (0, pivot - 1, pivot, U24):
        for b in (0, length - 1, length, U24):
            for fuel in (0, 4, 5, 16, 3 * rounds + 11, 1_000_000):
                yield a, b, fuel
    rng = Random(f"{SEED}:{name}")
    for _ in range(40):
        yield rng.randrange(U24 + 1), rng.randrange(length + 3), rng.randrange(100)
