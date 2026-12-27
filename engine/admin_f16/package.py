"""MRGADM01 application envelope and bounded scene, rules and labels loading."""
from dataclasses import dataclass
import json
import os
from pathlib import Path
import stat
from struct import Struct
import sys
from tempfile import TemporaryDirectory
from zlib import crc32

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "engine/ui_demo"))
from bundle import App, load as load_ui, _unique, link, System, require

MAGIC = b"MRGADM01"
HEADER = Struct("<8sIII")
MAX_UI, MAX_RULES, MAX_LABELS = 2 * 1024 * 1024, 65536, 4096
LABEL_KEYS = frozenset(("section", "heading", "customer", "first", "second", "create",
                        "status", "advance", "cancel", "orders", "metrics", "events", "filter"))


@dataclass(frozen=True)
class Package:
    ui: App
    rules: System
    labels: dict


def load(path):
    maximum = HEADER.size + MAX_UI + MAX_RULES + MAX_LABELS + 4
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        require(stat.S_ISREG(info.st_mode) and info.st_size <= maximum, "archivo administrativo inválido")
        data = stream.read(maximum + 1)
    require(HEADER.size + 4 <= len(data) == info.st_size, "longitud administrativa inválida")
    magic, ui_size, rules_size, labels_size = HEADER.unpack_from(data)
    require(magic == MAGIC and 0 < ui_size <= MAX_UI and 0 < rules_size <= MAX_RULES
            and 0 < labels_size <= MAX_LABELS, "cabecera administrativa inválida")
    end_ui = HEADER.size + ui_size
    end_rules = end_ui + rules_size
    require(end_rules + labels_size + 4 == len(data), "secciones administrativas inconsistentes")
    require(crc32(data[:-4]) == int.from_bytes(data[-4:], "little"), "CRC32 inválido")
    labels = json.loads(data[end_rules:-4], object_pairs_hook=_unique)
    require(type(labels) is dict and labels.keys() == LABEL_KEYS and
            all(type(text) is str and 0 < len(text) <= 80 and text.isprintable()
                for text in labels.values()), "rótulos administrativos inválidos")
    rules = System(link(json.loads(data[end_ui:end_rules], object_pairs_hook=_unique)))
    with TemporaryDirectory(prefix="mrg-admin-ui-") as folder:
        embedded = Path(folder) / "ui.mrg"
        embedded.write_bytes(data[HEADER.size:end_ui])
        ui = load_ui(embedded)
    return Package(ui, rules, labels)
