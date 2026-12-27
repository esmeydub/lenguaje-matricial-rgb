"""The bounded MRGUI001 single-file demo profile."""
from dataclasses import dataclass
import json
from pathlib import Path
from struct import Struct
import sys
from zlib import crc32

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "engine/components"), str(ROOT / "benchmarks")]
from link import MAX_BYTES, _unique, link
from system import System

MAGIC = b"MRGUI001"
HEADER = Struct("<8sHHII")
WIDTH, HEIGHT = 7, 3
LABEL_LIMIT = 8192
SCENES = (
    ((1, 0), (2, 0), (2, 1), (3, 1)),
    ((1, 1), (2, 0), (2, 1), (4, 0), (4, 1), (5, 0), (3, 2)),
    ((1, 2), (2, 0), (2, 1), (6, 0), (7, 0), (3, 1)),
)


@dataclass(frozen=True)
class Widget:
    tag: int
    operand: int
    label: str


@dataclass(frozen=True)
class App:
    scenes: tuple
    system: System


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def read_bytes(path):
    limit = HEADER.size + 3 * WIDTH * HEIGHT + LABEL_LIMIT + MAX_BYTES + 4
    with Path(path).open("rb") as file:
        data = file.read(limit + 1)
    require(len(data) <= limit, "archivo fuera del límite")
    return data


def load(path):
    data = read_bytes(path)
    require(len(data) >= HEADER.size + 4, "cabecera incompleta")
    magic, width, height, labels_size, catalog_size = HEADER.unpack_from(data)
    require((magic, width, height) == (MAGIC, WIDTH, HEIGHT), "perfil o geometría desconocidos")
    end_pixels = HEADER.size + 3 * width * height
    end_labels = end_pixels + labels_size
    require(0 < labels_size <= LABEL_LIMIT and 0 < catalog_size <= MAX_BYTES and
            end_labels + catalog_size + 4 == len(data), "longitudes inválidas")
    require(crc32(data[:-4]) == int.from_bytes(data[-4:], "little"), "CRC32 inválido")
    labels = json.loads(data[end_pixels:end_labels].decode("utf8"), object_pairs_hook=_unique)
    require(type(labels) is list and 0 < len(labels) <= 256 and
            all(type(s) is str and 0 < len(s) <= 160 and s.isprintable() for s in labels), "etiquetas inválidas")
    scenes = []
    for route, grammar in enumerate(SCENES):
        offset = HEADER.size + route * WIDTH * 3
        widgets = []
        for i in range(WIDTH):
            tag, op, label = data[offset + 3*i:offset + 3*i + 3]
            if i < len(grammar):
                require((tag, op) == grammar[i] and label < len(labels), "instrucción de interfaz inválida")
                widgets.append(Widget(tag, op, labels[label]))
            else:
                require((tag, op, label) == (0, 0, 0), "relleno de interfaz inválido")
        scenes.append(tuple(widgets))
    catalog = json.loads(data[end_labels:-4].decode("utf8"), object_pairs_hook=_unique)
    return App(tuple(scenes), System(link(catalog)))
