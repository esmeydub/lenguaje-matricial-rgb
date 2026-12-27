"""Exercise RGB source validation, code generation and host/device boundaries."""
from pathlib import Path
from struct import pack, unpack
import subprocess
import sys
from tempfile import TemporaryDirectory
from zlib import crc32

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backends/gpu"
SOURCE = ROOT / "examples/mrg_gpu/suma_vectores.mrg"
sys.path.insert(0, str(BACKEND))
from profile import c, decode, encode, glsl


def cmd(*args):
    return subprocess.run([BACKEND / "mrg", *args], capture_output=True, text=True, timeout=60)


def mutate(data, offset, byte):
    payload = bytearray(data[:-4])
    payload[offset] = byte
    return bytes(payload) + pack("<I", crc32(payload))


def rejected_sources(work):
    data = SOURCE.read_bytes()
    tests = (data[:-1], data + b"x", data[:-1] + bytes([data[-1] ^ 1]),
             mutate(data, 7, ord("2")), mutate(data, 8, 5), mutate(data, 10, 2),
             mutate(data, 12, 42), mutate(data, 13, 2), mutate(data, 14, 1),
             mutate(data, 16, 0), mutate(data, 18, 15), mutate(data, 19, 2),
             mutate(data, 21, 9), mutate(data, 22, 0), mutate(data, 23, 1))
    bad = work / "invalid.mrg"
    for damaged in tests:
        bad.write_bytes(damaged)
        try:
            decode(bad)
        except ValueError:
            continue
        raise AssertionError(f"invalid source accepted: {damaged.hex()}")
    return len(tests)


def main():
    device = sys.argv[1] if len(sys.argv) > 1 else "software"
    original = decode(SOURCE)
    assert SOURCE.read_bytes() == encode()
    assert original.evaluate(0xffffff, 1) == (0, 1)
    assert original.evaluate(0xffffffff, 1) == (0, 3)
    assert original.evaluate(0xfffffe, 1) == (0xffffff, 0)

    with TemporaryDirectory(prefix="mrg-vector-contracts-") as directory:
        work = Path(directory)
        rejected = rejected_sources(work)
        alternate = work / "doble.mrg"
        alternate.write_bytes(encode(first=1, second=0, left=0, right=0))
        changed = decode(alternate)
        assert "v0 + v0" in glsl(changed) and "v0 + v0" in c(changed)
        assert changed.evaluate(5, 8) == (16, 0)
        x, y, out = (work / name for name in ("a.u32", "b.u32", "output.bin"))
        x.write_bytes(pack("<5I", 5, 0xffffff, 0x1000000, 1, 0xfffffe))
        y.write_bytes(pack("<5I", 8, 1, 1, 0xffffffff, 1))
        result = cmd("run", SOURCE, x, y, out, "--device", device)
        assert result.returncode == 0, result.stderr
        expected = (13, 0, 0, 1, 0, 3, 0, 3, 0xffffff, 0)
        assert unpack("<10I", out.read_bytes()) == expected
        failure = cmd("run", alternate, x, y, out, "--device", device)
        assert failure.returncode == 1 and unpack("<10I", out.read_bytes()) == expected
        out.unlink()
        result = cmd("run", alternate, x, y, out, "--device", device)
        assert result.returncode == 0, result.stderr
        assert unpack("<10I", out.read_bytes()) == (16, 0, 2, 0, 0, 3, 0, 3, 2, 0)
        out.unlink()
        y.write_bytes(b"\x01")
        result = cmd("run", SOURCE, x, y, out, "--device", device)
        assert result.returncode == 1 and not out.exists()
        x.write_bytes(b"")
        y.write_bytes(b"")
        result = cmd("run", SOURCE, x, y, out, "--device", device)
        assert result.returncode == 0 and out.read_bytes() == b""
    print(f"GPU_VECTOR_CONTRACTS: PASS source_rejections={rejected} run_cases=5")


if __name__ == "__main__":
    main()
