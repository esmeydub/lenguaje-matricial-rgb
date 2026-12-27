"""Independent H4-E audits and defensive rejection cases."""
import argparse
from pathlib import Path
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
from zlib import crc32

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "benchmarks"))
from h4e.elf import BASE, ELF, MAX_ELF, PHDR, SECTION, Invalid, bounded, instructions, parse
from h4e.verify import compare, verify
from h4e.verify_code import audit, symbol
from h4e.wire import HEADER, read


def rejected(action, message):
    try:
        action()
    except Invalid as error:
        assert message in str(error), (message, error)
    else:
        raise AssertionError(f"checker accepted {message}")


def changed(data, offset, value):
    return data[:offset] + value + data[offset + len(value):]


def with_pixel(data, row, column, value):
    width, = struct.unpack_from("<H", data, 8)
    offset = HEADER.size + (row * width + column) * 3
    out = changed(data[:-4], offset, value.to_bytes(3, "big"))
    return out + struct.pack("<I", crc32(out))


def malformed_sources(compiler, directory):
    original = (directory / "entry-3.mrg").read_bytes()
    width, = struct.unpack_from("<H", original, 8)
    private = changed(original[:-4], 12, b"\0\0")
    nonzero_reserved = changed(original[:-4], 14, b"\x01\0")
    cases = (
        ("truncado", original[:-1], "Geometry"),
        ("crc", changed(original, len(original) - 1, bytes([original[-1] ^ 1])), "Integrity"),
        ("padding", with_pixel(original, 0, width - 1, 1), "Geometry"),
        ("entrada_privada", private + struct.pack("<I", crc32(private)), "Geometry"),
        ("reservado", nonzero_reserved + struct.pack("<I", crc32(nonzero_reserved)), "Geometry"),
        ("op_desconocida", with_pixel(original, 0, 10, 99), "Grammar"),
        ("llamada_ciclica", with_pixel(original, 8, 11, 8), "CallOrder"),
        ("prestamo_inexistente", with_pixel(original, 0, 11, 0x010000), "Lifetime"),
    )
    with TemporaryDirectory(prefix="mrg-e-bad-") as temp:
        dest = Path(temp) / "prohibido.elf"
        for label, data, reason in cases:
            bad = Path(temp) / f"{label}.mrg"
            bad.write_bytes(data)
            child = subprocess.run([compiler, "compile", bad, dest], capture_output=True, timeout=5)
            assert child.returncode == 1 and reason.encode() in child.stderr and not dest.exists(), (
                label, child.returncode, child.stderr,
            )
    return len(cases)


def malformed_elf(directory):
    source = read(directory / "entry-3.mrg")
    data = bounded(directory / "entry-3.elf", MAX_ELF)
    image = parse(data)
    mapping = {row.pc: row for row in instructions(image)}
    body = symbol(image, ".L0_body")
    header = ELF.unpack_from(data)
    text_flags = header[6] + SECTION.size + 8
    entry = symbol(image, "_start")
    error = symbol(image, ".L0_error")
    prologue = [mapping[body]]
    for _ in range(4):
        prologue.append(mapping[prologue[-1].end])
    guard = next(row for row in mapping.values() if row.op == "jae" and row.args == str(symbol(image, ".L0_bounds")))
    caller = next(row for row in mapping.values() if row.pc > entry and row.op == "call")
    cases = [
        ("ELF header", changed(data, 24, struct.pack("<Q", entry + 1))),
        ("RX load", changed(data, ELF.size + 4, struct.pack("<I", 7))),
        ("GNU stack", changed(data, ELF.size + PHDR.size + 4, struct.pack("<I", 7))),
        ("text coverage", changed(data, text_flags, struct.pack("<Q", 7))),
        ("entry I/O template", changed(data, caller.pc - BASE + 1, struct.pack("<i", body - caller.end))),
        ("frame alignment", changed(data, body - BASE + 3, b"\x20")),
        ("scalar slot bounds", changed(data, prologue[3].end - BASE - 1, b"\x7c")),
        ("overlapping scalar parameters", changed(data, prologue[3].end - BASE - 1, b"\x14")),
        ("index guard", changed(data, guard.pc - BASE + 1, b"\0")),
        ("error status and clearing", changed(data, error - BASE, b"\x0f\x05")),
    ]
    for message, bad in cases:
        rejected(lambda: audit(parse(bad), source), message)

    # Corrupt an actual forward jump into the interior of an instruction.
    j = next(row for row in mapping.values()
             if row.op == "jmp" and row.pc > body and row.end - row.pc == 2
             and row.args == str(symbol(image, ".L0_error")))
    bad = changed(data, j.end - BASE - 1, bytes([data[j.end - BASE - 1] + 1]))
    rejected(lambda: audit(parse(bad), source), "error status and clearing")
    j = next(row for row in mapping.values()
             if row.op == "je" and row.pc > symbol(image, ".L3_body") and row.end - row.pc == 2
             and not any(row.args == str(symbol(image, ".L3_" + label))
                         for label in ("overflow", "bounds", "fuel", "zero", "error", "cleanup")))
    step = j.end - BASE - 1
    wrong = changed(data, step, bytes([(data[step] + 1) % 256]))
    rejected(lambda: audit(parse(wrong), source), "target outside body")
    guard_interior = next(row.end for row in mapping.values()
                          if row.args == "(%rsp),%r11"
                          and symbol(image, ".L3_body") < row.pc < symbol(image, ".L3_overflow")
                          and 0 < row.end - j.end <= 127)
    into_guard = changed(data, step, struct.pack("<b", guard_interior - j.end))
    rejected(lambda: audit(parse(into_guard), source), "branch into a guard or operand sequence")
    return len(cases) + 3


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("compiler", type=Path)
    parser.add_argument("fixtures", type=Path)
    args = parser.parse_args()
    directory = args.fixtures
    candidate_count = 0
    totals = [0] * 6
    for item in sorted(directory.glob("*.mrg")):
        result = verify(read(item), bounded(item.with_suffix(".elf"), MAX_ELF), True)
        candidate_count += 1
        totals = [a + b for a, b in zip(totals, result.statuses)]
        print(f"H4E_VECTOR: {item.name} instructions={result.instructions} cases={result.vectors}")
    assert candidate_count == 11 and all(totals)
    bad_src = malformed_sources(args.compiler, directory)
    bad_elf = malformed_elf(directory)

    # Two own, structurally audited programs. Subtraction satisfies the
    # machine-level envelopes but differs from the addition source.
    addition = read(directory / "add.mrg")
    subtraction = bounded(directory / "sub.elf", MAX_ELF)
    audit(parse(subtraction), addition)
    rejected(lambda: compare(addition, subtraction, [(7, 2, 10)]), "semantic difference")
    print(f"H4E_CONTRACTS: PASS malformed_source={bad_src} malformed_elf={bad_elf} semantic_negative=1")
    print(f"H4E_DIFFERENTIAL: PASS programs={candidate_count} cases={sum(totals)} statuses={tuple(totals)}")


if __name__ == "__main__":
    main()
