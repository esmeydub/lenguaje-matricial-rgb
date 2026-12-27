"""Exercise the public CPU compiler with files and published ELF programs."""
import os
from pathlib import Path
from struct import pack, unpack
import subprocess
from tempfile import TemporaryDirectory
from zlib import crc32

from h4e.elf import instructions, parse
from h5_loop.cases import program

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "backends/cpu/mrg"
DEMO = ROOT / "examples/mrg_h4e/despacho.mrg"


def compile_at(work, source, output):
    return subprocess.run([CLI, "compile", source, output], cwd=work,
                          capture_output=True, text=True, timeout=150)


def run(path, a, b, fuel):
    child = subprocess.run([path], input=pack("<III", a, b, fuel),
                           capture_output=True, check=True, timeout=3)
    assert not child.stderr
    return unpack("<II", child.stdout)


def verify(work):
    source = work / "ciclo largo.mrg"
    source.write_bytes(program(4096, "capture"))
    output = work / "ciclo largo.elf"
    result = compile_at(work, source.name, output.name)
    assert result.returncode == 0 and "rewrites=1" in result.stdout, result.stderr
    elf = output.read_bytes()
    baseline = parse(elf)
    name = next(label for label in baseline.symbols if label.endswith("_loop"))
    first = baseline.symbols[name][0]
    last = baseline.symbols[name.replace("_loop", "_exit")][0]
    loop = [row for row in instructions(baseline) if first <= row.pc < last]
    assert len(loop) == 14 and sum(row.args == "(%rdi,%rcx,4),%eax" for row in loop) == 1
    assert not any(row.op.startswith("j") and int(row.args) <= row.pc for row in loop)
    assert run(output, 123, 3, 16387) == (123, 0)
    assert run(output, 123, 3, 16386) == (0, 4)
    assert run(output, 123, 4, 4) == (0, 4)
    assert run(output, 123, 4, 5) == (0, 5)

    demo = work / "despacho.elf"
    result = compile_at(work, DEMO, demo.name)
    assert result.returncode == 0 and "rewrites=0" in result.stdout, result.stderr
    assert demo.read_bytes() == DEMO.with_suffix(".elf").read_bytes()
    assert run(demo, 264, 24, 100) == (13, 0)

    existing = compile_at(work, DEMO, output.name)
    assert existing.returncode == 1 and output.read_bytes() == elf
    bad = work / "mala.mrg"
    bad.write_bytes(source.read_bytes()[:-1])
    rejected = compile_at(work, bad.name, "ausente.elf")
    assert rejected.returncode == 1 and "RGB geometry" in rejected.stderr

    bad_ir = work / "prestamo imposible.mrg"
    borrow = bytes.fromhex("000005000001000001000000")
    payload = source.read_bytes()[:-4]
    assert payload.count(borrow) == 1
    payload = payload.replace(borrow, bytes.fromhex("000005000002000001000000"))
    bad_ir.write_bytes(payload + pack("<I", crc32(payload)))
    rejected = compile_at(work, bad_ir.name, "ausente.elf")
    assert rejected.returncode == 1 and "IR:" in rejected.stderr, rejected.stderr
    assert not (work / "ausente.elf").exists()

    fifo = work / "fifo.mrg"
    os.mkfifo(fifo)
    rejected = compile_at(work, fifo.name, "ausente.elf")
    assert rejected.returncode == 1 and "regular .mrg" in rejected.stderr
    assert not (work / "ausente.elf").exists()
    print("CPU_CANONICAL_CONTRACTS: PASS published=2 rejected=4 loop_reads=1")


if __name__ == "__main__":
    with TemporaryDirectory(prefix="mrg-cpu-contracts-") as directory:
        verify(Path(directory))
