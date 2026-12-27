"""Binary directory, RGB payload and validated relocation for M01."""
from dataclasses import replace
from struct import Struct

from .model import CODE, Region, evaluate, require, width

LINEAR, EXPLICIT, GEOMETRIC = range(3)
HEADER = Struct(">4sBBHHH")
LINEAR_RECORD = Struct(">HBBH")
SPATIAL_RECORD = Struct(">HBBHHH")
BINDING = Struct(">H")
MAGIC = b"M01\x00"
MAX_DIMENSION, MAX_REGIONS = 512, 256


def encode(profile, dimensions, regions):
    """Serialize the bounded lab corpus. The decoder validates received bytes."""
    w, h = dimensions if profile != LINEAR else (0, 0)
    raster = bytearray(w * h * 3)
    table = bytearray()
    linear = bytearray()
    for r in regions:
        fields = (r.identity, r.kind, 0, r.dependency)
        require(r.kind == CODE or not r.binding, "arista desde un dato")
        if profile == LINEAR:
            table.extend(LINEAR_RECORD.pack(*fields))
            linear.extend(r.pixels)
        else:
            require(0 <= r.y < h and 0 <= r.x <= w - width(r.kind), "fuera de la matriz")
            require(len(r.pixels) == width(r.kind) * 3, "longitud de región inválida")
            table.extend(SPATIAL_RECORD.pack(*fields, r.x, r.y))
            offset = (r.y * w + r.x) * 3
            raster[offset:offset + len(r.pixels)] = r.pixels
        if r.kind == CODE and profile != GEOMETRIC:
            table.extend(BINDING.pack(r.binding))
    return HEADER.pack(MAGIC, profile, 0, w, h, len(regions)) + table + (linear if profile == LINEAR else raster)


def decode(blob):
    require(len(blob) >= HEADER.size, "encabezado truncado")
    magic, profile, reserved, w, h, count = HEADER.unpack_from(blob)
    require(magic == MAGIC and profile in (LINEAR, EXPLICIT, GEOMETRIC) and not reserved,
            "versión o perfil inválido")
    require(1 <= count <= MAX_REGIONS, "cantidad de regiones inválida")
    if profile == LINEAR:
        require(w == h == 0, "perfil lineal con dimensiones")
    else:
        require(1 <= w <= MAX_DIMENSION and 1 <= h <= MAX_DIMENSION, "dimensiones inválidas")
    record = LINEAR_RECORD if profile == LINEAR else SPATIAL_RECORD
    cursor = HEADER.size
    directory = []
    previous = 0
    for _ in range(count):
        require(cursor + record.size <= len(blob), "directorio truncado")
        identity, kind, flags, dependency, *position = record.unpack_from(blob, cursor)
        cursor += record.size
        require(identity > previous and not flags, "identidad, orden o flags inválidos")
        previous = identity
        span = width(kind)
        binding = 0
        if kind == CODE and profile != GEOMETRIC:
            require(cursor + BINDING.size <= len(blob), "enlace truncado")
            binding, = BINDING.unpack_from(blob, cursor)
            cursor += BINDING.size
        directory.append((identity, kind, binding, dependency, position, span))
    payload = memoryview(blob)[cursor:]
    if profile != LINEAR:
        require(len(payload) == w * h * 3, "longitud de matriz inválida")
    occupied = bytearray(w * h)
    regions, starts = {}, {}
    cursor = 0
    for identity, kind, binding, dependency, position, span in directory:
        if profile == LINEAR:
            x = y = 0
            pixel = cursor
            cursor += span
        else:
            x, y = position
            require(x + span <= w and y < h, "región fuera de la matriz")
            pixel = y * w + x
            require(not any(occupied[pixel:pixel + span]), "solapamiento")
            occupied[pixel:pixel + span] = b"\x01" * span
            starts[x, y] = identity
        pixels = bytes(payload[pixel * 3:(pixel + span) * 3])
        require(len(pixels) == span * 3, "píxeles truncados")
        regions[identity] = Region(identity, kind, x, y, binding, dependency, pixels)
    if profile == LINEAR:
        require(cursor * 3 == len(payload), "bytes lineales sobrantes")
    else:
        require(all(used or not any(payload[i * 3:i * 3 + 3]) for i, used in enumerate(occupied)),
                "hueco con contenido")

    return evaluate(regions, starts if profile == GEOMETRIC else None)


def relocate(profile, dimensions, regions, offsets):
    """Move selected IDs atomically when edges, values and results are preserved."""
    require(profile in (EXPLICIT, GEOMETRIC), "perfil sin coordenadas")
    original = decode(encode(profile, dimensions, regions))
    proposed = []
    require(set(offsets) <= {r.identity for r in regions}, "identidad de traslado desconocida")
    for region in regions:
        dx, dy = offsets.get(region.identity, (0, 0))
        proposed.append(replace(region, x=region.x + dx, y=region.y + dy))
    encoded = encode(profile, dimensions, proposed)
    require(decode(encoded) == original, "el traslado cambia el grafo")
    return encoded
