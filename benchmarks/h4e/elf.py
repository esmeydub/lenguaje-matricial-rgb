"""Bounded ELF64 reader and flat disassembly for H4-E."""
from dataclasses import dataclass
from pathlib import Path
import re
from struct import Struct
import subprocess
from tempfile import TemporaryDirectory

ELF = Struct("<16sHHIQQQIHHHHHH")
PHDR = Struct("<IIQQQQQQ")
SECTION = Struct("<IIQQQQIIQQ")
SYMBOL = Struct("<IBBHQQ")
BASE = 0x400000
TEXT = ELF.size + 2 * PHDR.size
MAX_ELF = 4 * 1024 * 1024


class Invalid(ValueError):
    pass


def require(ok, message):
    if not ok:
        raise Invalid(message)


def bounded(path, maximum):
    with Path(path).open("rb") as file:
        result = file.read(maximum + 1)
    require(len(result) <= maximum, "file limit")
    return result


def name(table, offset):
    require(0 <= offset < len(table), "string offset")
    end = table.find(b"\0", offset)
    require(end >= 0, "unterminated string")
    try:
        return table[offset:end].decode("ascii")
    except UnicodeDecodeError as error:
        raise Invalid("symbol encoding") from error


@dataclass(frozen=True)
class Image:
    entry: int
    code: bytes
    symbols: dict


def parse(data):
    require(TEXT <= len(data) <= MAX_ELF, "ELF size")
    (ident, kind, isa, version, entry, phoff, shoff, flags,
     ehsize, phsize, phnum, shsize, shnum, names) = ELF.unpack_from(data)
    require(ident == b"\x7fELF\x02\x01\x01" + b"\0" * 9 and (kind, isa, version, flags) == (2, 62, 1, 0),
            "ELF identity")
    require((entry, phoff, ehsize, phsize, phnum, shsize, shnum, names)
            == (BASE + TEXT, ELF.size, ELF.size, PHDR.size, 2, SECTION.size, 5, 4), "ELF header")
    require(shoff % 8 == 0 and TEXT <= shoff and shoff + shnum * shsize == len(data), "sections table")
    load = PHDR.unpack_from(data, phoff)
    stack = PHDR.unpack_from(data, phoff + PHDR.size)
    end = load[5]
    require(load == (1, 5, 0, BASE, BASE, end, end, 4096) and TEXT < end <= shoff, "RX load")
    require(stack == (0x6474e551, 6, 0, 0, 0, 0, 0, 8), "GNU stack")
    sections = [SECTION.unpack_from(data, shoff + i * shsize) for i in range(shnum)]
    require(not any(sections[0]), "null section")
    _, text, syms, strings, section_names = sections
    require(text[1:] == (1, 6, entry, TEXT, end - TEXT, 0, 0, 1, 0), "text coverage")
    require(syms[1:4] == (2, 0, 0) and syms[6] == 3 and syms[8:] == (8, SYMBOL.size), "symbol section")
    require(syms[4] % 8 == 0 and syms[5] % SYMBOL.size == 0 and syms[5] > 0, "symbol size")
    require(0 < syms[7] <= syms[5] // SYMBOL.size, "local symbol count")
    require(all(section[1:4] == (3, 0, 0) and section[6:] == (0, 0, 1, 0)
                for section in (strings, section_names)), "string sections")
    position = end
    for section in (syms, strings, section_names):
        offset, size = section[4:6]
        require(position <= offset <= shoff and 0 < size <= shoff - offset, "section extent")
        require(not any(data[position:offset]), "padding")
        position = offset + size
    require(not any(data[position:shoff]), "table padding")
    shstrings = data[section_names[4]:section_names[4] + section_names[5]]
    require([name(shstrings, s[0]) for s in sections] == ["", ".text", ".symtab", ".strtab", ".shstrtab"],
            "section names")
    names = data[strings[4]:strings[4] + strings[5]]
    symbols = {}
    for at in range(syms[4], syms[4] + syms[5], SYMBOL.size):
        label, info, other, section, address, size = SYMBOL.unpack_from(data, at)
        if section != 1:
            continue
        label = name(names, label)
        require(label and label not in symbols and other == 0 and info in (0, 18)
                and entry <= address < BASE + end and size <= BASE + end - address, "text symbol")
        symbols[label] = (address, size)
    require("_start" in symbols and symbols["_start"][0] == entry, "entry symbol")
    return Image(entry, data[TEXT:end], symbols)


@dataclass(frozen=True)
class Instruction:
    pc: int
    end: int
    op: str
    args: str


LINE = re.compile(r"^\s*([0-9a-f]+):\s*((?:[0-9a-f]{2}[ \t]+)+)(\S[^\n]*?)\s*$")


def instructions(image):
    # Disassemble RX bytes as a flat file. ELF symbol or section metadata
    # cannot steer this decode or hide a gap in the executable range.
    with TemporaryDirectory(prefix="mrg-e-audit-") as directory:
        file = Path(directory) / "text.bin"
        file.write_bytes(image.code)
        result = subprocess.run(
            ["objdump", "-D", "-z", "-w", "-b", "binary", "-m", "i386:x86-64",
             "-Matt", f"--adjust-vma={image.entry}", file],
            check=True, capture_output=True, text=True, timeout=15, env={"LC_ALL": "C", "PATH": "/usr/bin:/bin"},
        )
    output = []
    cursor = image.entry
    for line in result.stdout.splitlines():
        match = LINE.match(line)
        if not match:
            continue
        addr, encoded, instruction = match.groups()
        addr = int(addr, 16)
        data = bytes.fromhex(encoded)
        start = addr - image.entry
        require(addr == cursor and image.code[start:start + len(data)] == data, "disassembly coverage")
        cursor += len(data)
        op, *parts = instruction.split(None, 1)
        args = parts[0].split("#", 1)[0].strip() if parts else ""
        if op == "rep":
            op, args = "rep stos", args.removeprefix("stos").strip()
        if op.startswith("j") or op == "call":
            require(re.fullmatch(r"(?:0x)?[0-9a-f]+(?: <[^>]+>)?", args), "indirect control transfer")
            args = str(int(args.split()[0], 16))
        # Normalize base-zero stack slots and hexadecimal constants.
        args = re.sub(r"0x[0-9a-f]+", lambda m: str(int(m[0], 16)), args)
        output.append(Instruction(addr, cursor, op, args))
    require(cursor == image.entry + len(image.code), "incomplete disassembly")
    return output
