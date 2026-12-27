"""Edit one named scalar MRGE0001 region and send it to the audited compiler."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from zlib import crc32

from .binary import read_regular

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "benchmarks"))
from h4e.wire import HEADER, MAX_FILE, read

TYPES = {"u24": 0, "bool": 1}
BINARY = {"add": 2, "sub": 3, "mul": 4, "div": 5, "lt": 6, "eq": 7}
OP_NAMES = {code: name for name, code in BINARY.items()} | {1: "literal", 8: "select"}
NAME = r"[A-Za-z_][A-Za-z_0-9]{0,31}"
U24 = 0xffffff


def require(condition, diagnostic):
    if not condition:
        raise ValueError(diagnostic)


def unique(pairs):
    obj = {}
    for key, value in pairs:
        require(key not in obj, f"campo duplicado: {key}")
        obj[key] = value
    return obj


def document(path):
    try:
        return json.loads(read_regular(path, 65536), object_pairs_hook=unique)
    except RecursionError as error:
        raise ValueError("documento demasiado anidado") from error


def layout_names(path, count):
    obj = document(path)
    require(isinstance(obj, dict) and obj.keys() == {"format", "rows"}
            and obj["format"] == "MRGE-REGIONS-1", "mapa de regiones inválido")
    names = obj["rows"]
    require(isinstance(names, list) and len(names) == count
            and all(isinstance(name, str) and re.fullmatch(fr"{NAME}(?:/{NAME}){{0,3}}", name) for name in names)
            and len(set(names)) == count, "el mapa debe identificar cada fila exactamente una vez")
    return names


def source_rows(data):
    _, width, height, _, _ = HEADER.unpack_from(data)
    rows = []
    for y in range(height):
        offset = HEADER.size + 3 * width * y
        end = offset + 3 * (1 + int.from_bytes(data[offset:offset + 3], "big"))
        rows.append(data[offset + 3:end])
    return rows


def encode_rows(rows, entry):
    width = max(len(row) // 3 for row in rows) + 1
    require(width <= 8192, "la región excede el ancho MRGE0001")
    payload = HEADER.pack(b"MRGE0001", width, len(rows), entry, 0)
    payload += b"".join((len(row) // 3).to_bytes(3, "big") + row.ljust(3 * (width - 1), b"\0") for row in rows)
    return payload + crc32(payload).to_bytes(4, "little")


def editable(function):
    block = function.body
    if (function.mode != 0 or block.params != (0, 0) or block.output != 2 or len(block.steps) != 1):
        return False
    step = block.steps[0]
    return step[0] == 0 and step[1:3] == ((0, 1), (0, 0)) and step[4][step[3]][0] == 0


def describe(function):
    _, _, _, output, nodes = function.body.steps[0]
    arguments = ("primero", "segundo")
    names, steps = [], []
    for kind, op, *values in nodes:
        if op == 0:
            require(values[0] < len(arguments), "índice de entrada inválido")
            names.append(arguments[values[0]])
            continue
        require(op in OP_NAMES, "operación fuera del subconjunto regional")
        if op != 1:
            require(all(index < len(names) for index in values), "referencia de expresión inválida")
            values = [names[index] for index in values]
        name = f"valor_{len(names)}"
        names.append(name)
        steps.append({"id": name, "op": OP_NAMES[op], "args": values, "type": ("u24", "bool")[kind]})
    return {"inputs": arguments, "steps": steps, "result": names[output]}


def inspect(data, source, names):
    return {
        "profile": "MRGE0001",
        "revision": sha256(data).hexdigest(),
        "entry": names[source.entry],
        "regions": [
            {"name": name, "row": index, "editable_expression": editable(function),
             "module": function.module, "public": bool(function.public),
             **({"expression": describe(function)} if editable(function) else {})}
            for index, (name, function) in enumerate(zip(names, source.functions, strict=True))
        ],
    }


def load(source, layout, snapshot):
    data = read_regular(source, MAX_FILE)
    snapshot.write_bytes(data)
    program = read(snapshot)
    names = layout_names(layout, len(program.functions))
    return data, program, names


def inspect_regions(source, layout):
    with TemporaryDirectory(prefix="mrg-regions-") as directory:
        return inspect(*load(source, layout, Path(directory) / "base.mrg"))


def expression(body, result):
    """Lower named, typed, local arithmetic to MRGE expression records."""
    require(isinstance(body, list) and 1 <= len(body) <= 256, "se requieren entre 1 y 256 pasos")
    symbols = {"primero": (0, "u24"), "segundo": (1, "u24")}
    nodes = [0, 0, 0, 0, 0, 1]  # U24 inputs 0 and 1

    def operand(name, kind, location):
        require(isinstance(name, str) and name in symbols, f"{location}: referencia desconocida")
        index, actual = symbols[name]
        require(actual == kind, f"{location}: se esperaba {kind}, se recibió {actual}")
        return index

    for position, step in enumerate(body, 2):
        location = f"paso {position - 1}"
        require(isinstance(step, dict) and step.keys() == {"id", "op", "args"}, f"{location}: estructura inválida")
        name, op, args = step["id"], step["op"], step["args"]
        require(isinstance(name, str) and re.fullmatch(NAME, name) and name not in symbols,
                f"{location}: identificador duplicado o inválido")
        location = f"{location} ({name})"
        require(isinstance(op, str) and isinstance(args, list), f"{location}: operación inválida")
        kind = "u24"
        if op == "literal":
            require(len(args) == 1 and type(args[0]) is int and 0 <= args[0] <= U24, f"{location}: literal U24 inválido")
            tag, refs = 1, args
        elif op in BINARY:
            require(len(args) == 2, f"{location}: se requieren dos operandos")
            tag, refs = BINARY[op], [operand(arg, "u24", location) for arg in args]
            if op in ("lt", "eq"):
                kind = "bool"
        elif op == "select":
            require(len(args) == 3, f"{location}: se requieren condición y dos valores")
            tag = 8
            refs = [operand(arg, kind, location) for arg, kind in zip(args, ("bool", "u24", "u24"), strict=True)]
        else:
            raise ValueError(f"{location}: operación fuera del subconjunto regional")
        symbols[name] = position, kind
        nodes.extend((TYPES[kind], tag, *refs))
    index = operand(result, "u24", "resultado")
    return (0, 2, 0, 1, 2, 0, 0, index, len(symbols), *nodes)


def function_row(module, public, step):
    words = (module, public, 0, 0, 2, 0, 0, 2, 1, *step)
    return b"".join(word.to_bytes(3, "big") for word in words)


def build_region(source, layout, proposal, output, allowed, compile_native):
    output = Path(output).absolute()
    require(not output.exists() and not output.is_symlink(), "el directorio de salida ya existe")
    require(output.parent.is_dir(), "el directorio padre de salida no existe")
    patch = document(proposal)
    require(isinstance(patch, dict) and patch.keys() == {"region", "revision", "steps", "result"},
            "estructura de edición inválida")
    target = patch["region"]
    require(isinstance(target, str) and target == allowed, "región fuera de la autorización")
    with TemporaryDirectory(prefix=".mrg-edit-", dir=output.parent) as directory:
        work = Path(directory)
        data, program, names = load(source, layout, work / "base.mrg")
        require(patch["revision"] == sha256(data).hexdigest(), "revisión obsoleta")
        require(target in names, "región desconocida")
        index = names.index(target)
        function = program.functions[index]
        require(editable(function), "la región requiere una expresión escalar U24(U24,U24)")
        try:
            step = expression(patch["steps"], patch["result"])
        except ValueError as error:
            raise ValueError(f"{target}: {error}") from error
        rows = source_rows(data)
        rows[index] = function_row(function.module, function.public, step)
        edited = encode_rows(rows, program.entry)
        source_out, elf_out = work / "programa.mrg", work / "programa.elf"
        source_out.write_bytes(edited)
        message = compile_native(source_out, elf_out)
        output.mkdir(mode=0o700)
        try:
            (output / source_out.name).hardlink_to(source_out)
            (output / elf_out.name).hardlink_to(elf_out)
            return {"region": target, "revision": sha256(edited).hexdigest(),
                    "source": str(output / source_out.name), "elf": str(output / elf_out.name),
                    "compiler": message}
        except BaseException:
            for name in (source_out.name, elf_out.name):
                (output / name).unlink(missing_ok=True)
            output.rmdir()
            raise
