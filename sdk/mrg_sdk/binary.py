"""Bounded little-endian codecs for the public MRG profiles."""
from itertools import islice
import os
from pathlib import Path
import stat
from struct import Struct, iter_unpack

U32 = Struct("<I")
PAIR = Struct("<II")
REDUCTION = Struct("<QI")
CPU_INPUT = Struct("<III")
MAX_ELEMENTS = 4194304


def unsigned(value):
    if type(value) is not int or not 0 <= value <= 0xffffffff:
        raise ValueError("expected an unsigned 32-bit integer")
    return value


def read_regular(path, maximum):
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size > maximum:
            raise ValueError(f"expected a bounded regular file: {path}")
        data = stream.read(maximum + 1)
        if len(data) != info.st_size:
            raise ValueError(f"file length changed: {path}")
    return data


def write_u32(path, values):
    data = bytearray()
    for index, word in enumerate(islice(values, MAX_ELEMENTS + 1)):
        if index >= MAX_ELEMENTS:
            raise ValueError("too many u32 elements")
        data.extend(U32.pack(unsigned(word)))
    with Path(path).open("xb") as stream:
        stream.write(data)


def read_u32(path):
    data = read_regular(path, MAX_ELEMENTS * U32.size)
    if len(data) % U32.size:
        raise ValueError("incomplete u32 word")
    return tuple(word for word, in iter_unpack(U32.format, data))


def read_vector(path):
    data = read_regular(path, MAX_ELEMENTS * PAIR.size)
    if len(data) % PAIR.size:
        raise ValueError("incomplete vector result")
    return tuple(iter_unpack(PAIR.format, data))


def read_reduction(path):
    data = read_regular(path, REDUCTION.size)
    if len(data) != REDUCTION.size:
        raise ValueError("expected a 12-byte reduction result")
    return REDUCTION.unpack(data)
