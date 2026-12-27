"""Exercise the MRG matrix file, exact product and CLI rejections."""
from pathlib import Path
from struct import pack, unpack
import subprocess
import sys
from tempfile import TemporaryDirectory
from zlib import crc32

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backends/gpu/matmul"
SOURCE = ROOT / "examples/mrg_gpu/multiplicar_matrices.mrg"
sys.path.insert(0, str(BACKEND))
from profile import decode, encode


def command(device, source, shape, left, right, out):
    return subprocess.run([BACKEND / "mrg", "run", source, *map(str, shape), left, right,
                           out, "--device", device], capture_output=True, text=True, timeout=30)


def mutate(data, index):
    payload = bytearray(data[:-4])
    payload[index] = 9
    return bytes(payload) + pack("<I", crc32(payload))


def check(device, work):
    bad, left, right, out = (work / name for name in ("bad.mrg", "a.u32", "b.u32", "c.u32"))
    original = SOURCE.read_bytes()
    assert original == encode() == decode(SOURCE)
    corruption = [original[:-1], original + b"!", original[:-1] + bytes([original[-1] ^ 1])]
    corruption.extend(mutate(original, index) for index in (3, 8, 10, *range(12, 24)))
    for data in corruption:
        bad.write_bytes(data)
        try:
            decode(bad)
        except ValueError:
            continue
        raise AssertionError(f"damaged source accepted: {data.hex()}")

    for m, k, n in ((1, 1, 1), (2, 3, 4), (17, 33, 19), (1, 1024, 1)):
        if k == 1024:
            a, b = [255] * k, [255] * k
        else:
            a = [(3 * i + 1) % 251 for i in range(m * k)]
            b = [(7 * i + 2) % 253 for i in range(k * n)]
        expected = tuple(sum(a[i*k+p] * b[p*n+j] for p in range(k)) for i in range(m) for j in range(n))
        left.write_bytes(pack(f"<{len(a)}I", *a))
        right.write_bytes(pack(f"<{len(b)}I", *b))
        result = command(device, SOURCE, (m, k, n), left, right, out)
        assert result.returncode == 0, result.stderr
        assert unpack(f"<{m*n}I", out.read_bytes()) == expected
        out.unlink()

    left.write_bytes(pack("<I", 1))
    right.write_bytes(pack("<I", 256))
    result = command(device, SOURCE, (1, 1, 1), left, right, out)
    assert result.returncode == 1 and "outside U8" in result.stderr and not out.exists()
    for shape in ((0, 1, 1), (1, 1025, 1), (2, 1, 1)):
        assert command(device, SOURCE, shape, left, right, out).returncode == 1 and not out.exists()
    assert command(device, bad, (1, 1, 1), left, right, out).returncode == 1 and not out.exists()
    out.write_bytes(b"sentinel")
    assert command(device, SOURCE, (1, 1, 1), left, right, out).returncode == 1
    assert out.read_bytes() == b"sentinel"
    print(f"GPU_MATMUL_CONTRACTS: PASS products=4 rejected_sources={len(corruption)} rejected_runs=6")


if __name__ == "__main__":
    device = sys.argv[1] if len(sys.argv) > 1 else "software"
    with TemporaryDirectory(prefix="mrg-matmul-contracts-") as folder:
        check(device, Path(folder))
