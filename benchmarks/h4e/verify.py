"""Check ELF structure and instruction templates, then optionally compare execution."""
import argparse
import os
from dataclasses import dataclass
from pathlib import Path
from random import Random
from struct import pack, unpack
import subprocess
from tempfile import TemporaryDirectory

from .elf import Invalid, MAX_ELF, bounded, parse, require
from .reference import U24, evaluate
from .verify_code import audit
from .wire import read


@dataclass(frozen=True)
class Verification:
    instructions: int
    vectors: int
    statuses: tuple[int, ...]


def vectors(seed=1604):
    # Include exact and one-less fuel for the C2 public fixtures and long loop.
    for left in (0, 1, 4, U24 - 1, U24, U24 + 1):
        for right in (0, 1, 3, 4, 254, 255):
            for fuel in (0, 1, 4, 8, 17, 32):
                yield left, right, fuel
    for left, right in ((1, 2), (9, 1), (9, 0), (U24, 3)):
        for fuel in (2, 3, 5, 7, 12, 13, 15, 16, 30, 31, 32, 16386, 16387,
                     1_000_000, 1_000_001):
            yield left, right, fuel
    generator = Random(seed)
    for _ in range(64):
        yield generator.randrange(U24 + 1), generator.randrange(256), generator.randrange(40)


def compare(source, data, inputs):
    counts = [0] * 6
    with TemporaryDirectory(prefix="mrg-e-run-") as directory:
        executable = Path(directory) / "image"
        executable.write_bytes(data)
        executable.chmod(0o700)
        for args in inputs:
            expected = evaluate(source, *args)
            result = subprocess.run([executable], input=pack("<III", *args), capture_output=True,
                                    check=False, env={}, cwd=directory, timeout=3)
            require(result.returncode == 0 and len(result.stdout) == 8 and not result.stderr,
                    f"native transport {args}")
            actual = unpack("<II", result.stdout)
            require(actual == expected, f"semantic difference {args}: {actual} != {expected}")
            counts[actual[1]] += 1
    return tuple(counts)


def verify(source, data, run):
    count = audit(parse(data), source)
    observed = compare(source, data, vectors()) if run else (0,) * 6
    return Verification(count, sum(observed), observed)


def publish(path, data):
    # Publish the same bytes that were checked. A link in the destination
    # directory is atomic and fails if the pathname already exists.
    with TemporaryDirectory(prefix=".mrg-e-", dir=path.parent) as directory:
        staged = Path(directory) / "verified.elf"
        staged.write_bytes(data)
        staged.chmod(0o700)
        os.link(staged, path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("elf", type=Path)
    parser.add_argument("--compare", action="store_true", help="run an ELF produced by the local toolchain")
    parser.add_argument("--publish", type=Path, help="write a new executable after both checks")
    args = parser.parse_args()
    if args.publish and not args.compare:
        parser.error("--publish requires --compare")
    try:
        source = read(args.source)
        data = bounded(args.elf, MAX_ELF)
        outcome = verify(source, data, args.compare)
        if args.publish:
            publish(args.publish, data)
    except (Invalid, OSError, subprocess.SubprocessError) as error:
        parser.exit(1, f"H4E_REJECT: {error}\n")
    print(f"H4E_ELF: PASS instructions={outcome.instructions}")
    if args.compare:
        print(f"H4E_SEMANTIC: PASS vectors={outcome.vectors} statuses={outcome.statuses}")


if __name__ == "__main__":
    main()
