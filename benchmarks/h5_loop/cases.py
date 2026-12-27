"""Wire programs independent of the optimizing compiler and its allocation plan."""
from struct import pack
from zlib import crc32

from h5.corpus import block, region_words


def program(count, form):
    owner = loan = region_words(0, 1)
    mode = int(form == "write")
    index = 0 if form == "state" else 2
    body = [[5, owner, loan, mode], [9, loan, index], [6, loan]]
    value = 3
    if form == "write":
        body.insert(1, [10, loan, index, 0])
    if form == "unused":
        value = 1
    arm = [2, 0, 1, *block([0, 0, 0], value, body)]
    steps = [[4, owner, 4, 0], [3, count, 1, *arm], [8, owner]]
    if form == "nested":
        steps[1] = [3, 2, 1, 2, 0, 1,
                    *block([0, 0, 0], 3, [[3, count, 0, 2, 1, 2, *block([0, 0, 0], value, body)]])]
    row = [1, 1, 0, 0, *block([0, 0], 2, steps)]
    data = pack("<8s4H", b"MRGE0001", 1 + len(row), 1, 0, 0)
    data += b"".join(word.to_bytes(3, "big") for word in (len(row), *row))
    return data + pack("<I", crc32(data))


def fixtures(directory):
    for count, form, expected in (
        (0, "capture", 0), (1, "capture", 0), (2, "capture", 1), (17, "capture", 1),
        (4096, "capture", 1), (17, "state", 0), (17, "write", 0), (17, "unused", 0),
        (17, "nested", 1),
    ):
        path = directory / f"{form}-{count}.mrg"
        path.write_bytes(program(count, form))
        budget = 3 + 4 * count if form != "nested" else 3 + 2 * (2 + 4 * count)
        if form == "write":
            budget += count
        fuel = sorted({0, 1, 2, 3, 4, 5, 6, 7, budget - 1, budget, budget + 1, 1000000})
        yield path, expected, ((a, b, f) for a in (0, 1, 3, 4, 16777215)
                               for b in (0, 3, 4, 16777215) for f in fuel)
