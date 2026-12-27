"""Compile and exercise regions through the existing B016-A frontend."""
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from .contracts import MAX_U24, Rejected


class NativeToolchain:
    def __init__(self, compiler):
        self._compiler = Path(compiler).resolve(strict=True)

    def compile(self, name, source):
        if type(source) is not bytes or not 40 <= len(source) <= 4136 or not source.startswith(b"MRG00001"):
            raise Rejected("source_format", name)
        with TemporaryDirectory(prefix="mrg-m05-build-") as scratch:
            path = Path(scratch)
            (path / "region.mrg").write_bytes(source)
            inputs = (
                ("check", "region.mrg"),
                ("compile", "region.mrg", "-o", "region.elf"),
                ("verify", "region.elf"),
            )
            for arguments in inputs:
                result = self._call([self._compiler, *arguments], path, name)
                if result.returncode:
                    raise Rejected("compiler_rejected", name)
            return (path / "region.elf").read_bytes()

    def invoke(self, name, elf, first, second):
        if any(type(v) is not int or not 0 <= v <= MAX_U24 for v in (first, second)):
            raise Rejected("native_input", name)
        payload = first.to_bytes(3, "little") + second.to_bytes(3, "little")
        with TemporaryDirectory(prefix="mrg-m05-run-") as scratch:
            path = Path(scratch)
            executable = path / "region.elf"
            executable.write_bytes(elf)
            executable.chmod(0o700)
            result = self._call([executable], path, name, payload)
        if result.returncode == 2 and not result.stdout:
            raise Rejected("arithmetic", name)
        if result.returncode != 0 or len(result.stdout) != 3:
            raise Rejected("native_execution", name)
        return int.from_bytes(result.stdout, "little")

    @staticmethod
    def _call(arguments, cwd, name, payload=None):
        try:
            return subprocess.run(arguments, cwd=cwd, env={}, input=payload, capture_output=True,
                                  check=False, timeout=5)
        except (OSError, subprocess.TimeoutExpired) as error:
            raise Rejected("native_unavailable", name) from error


def check_behavior(toolchain, name, elf):
    """Small publication-time contract cases, with further differential tests separately."""
    cases = {
        "embalaje": ((0, 24, 0), (24, 24, 1), (25, 24, 2), (MAX_U24, 1, MAX_U24),
                    (MAX_U24, 65535, 257)),
        "tarifa": ((0, 100, 0), (1, 100, 350), (40, 100, 4250), (41, 100, 4600),
                   (MAX_U24, 65535, None)),
    }
    for a, b, expected in cases[name]:
        try:
            actual = toolchain.invoke(name, elf, a, b)
        except Rejected as error:
            if expected is None and error.code == "arithmetic":
                continue
            raise Rejected("behavior", name) from error
        if actual != expected:
            raise Rejected("behavior", name)
