"""End-to-end RGB reduction and rejection cases."""
from pathlib import Path
from struct import pack, unpack
import subprocess
import sys
from tempfile import TemporaryDirectory
from zlib import crc32

ROOT = Path(__file__).resolve().parents[1]
REDUCTION = ROOT / "backends/gpu/reduction"
SOURCE = ROOT / "examples/mrg_gpu/reducir_suma.mrg"
sys.path.insert(0, str(REDUCTION))
from profile import decode, encode, reference


def replace(data, offset, value):
    payload = bytearray(data[:-4])
    payload[offset] = value
    return bytes(payload) + pack("<I", crc32(payload))


def run(device, source, vector, destination):
    return subprocess.run([REDUCTION / "mrg", "run", source, vector, destination, "--device", device],
                          capture_output=True, text=True, timeout=40)


def main():
    device = sys.argv[1] if len(sys.argv) > 1 else "software"
    contents = SOURCE.read_bytes()
    assert contents == encode() == decode(SOURCE)
    corrupt = [contents[:-1], contents + b"!", contents[:-1] + bytes([contents[-1] ^ 1])]
    corrupt.extend(replace(contents, i, 9) for i in (3, 8, 10, *range(12, 21)))
    with TemporaryDirectory(prefix="mrg-reduction-contracts-") as directory:
        work = Path(directory)
        source, vector, target = (work / name for name in ("bad.mrg", "vector.u32", "result.bin"))
        for bad in corrupt:
            source.write_bytes(bad)
            try:
                decode(source)
            except ValueError:
                continue
            raise AssertionError(f"accepted invalid reduction RGB {bad.hex()}")
        cases = ([], [9], [17] * 256, [0xffffff] * 257, [0xffffff] * 513, [1] * 524288 + [123],
                 [1] * 256 + [0x1000000], [0xffffffff] + [1] * 512)
        for values in cases:
            vector.write_bytes(pack(f"<{len(values)}I", *values))
            result = run(device, SOURCE, vector, target)
            assert result.returncode == 0, result.stderr
            assert unpack("<QI", target.read_bytes()) == reference(values)
            target.unlink()
        vector.write_bytes(b"\x01")
        assert run(device, SOURCE, vector, target).returncode == 1 and not target.exists()
        vector.write_bytes(b"")
        assert run(device, source, vector, target).returncode == 1 and not target.exists()
        target.write_bytes(b"sentinel")
        assert run(device, SOURCE, vector, target).returncode == 1 and target.read_bytes() == b"sentinel"
    print(f"GPU_REDUCTION_CONTRACTS: PASS accepted={len(cases)} rejected_sources={len(corrupt)} rejected_runs=3")


if __name__ == "__main__":
    main()
