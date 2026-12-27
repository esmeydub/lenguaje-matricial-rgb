"""Route stable SDK calls into the existing versioned profile implementations."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from .binary import CPU_INPUT, PAIR, read_regular, unsigned

VERSION = "0.1.0-experimental.1"
ROOT = Path(__file__).resolve().parents[2]
BINARY = ("MRGE0001", "MRGV0001", "MRGR0001", "MRGM0001", "MRGUI001", "MRGADM01")
CATALOG = "MRG-COMPONENTS-1"
GPU_ROUTES = {"MRGV0001": ("backends/gpu/mrg", 2),
              "MRGR0001": ("backends/gpu/reduction/mrg", 1),
              "MRGM0001": ("backends/gpu/matmul/mrg", 2)}
DESKTOP = {"MRGUI001": "engine/ui_demo/mrg-ui", "MRGADM01": "engine/admin_f16/mrg-admin"}
SOURCE_LIMIT = 3 * 1024 * 1024


class MRGError(RuntimeError):
    def __init__(self, message, status=1):
        super().__init__(message)
        self.status = status


def identify(path):
    """Identify a recognized container by its header. Full checks run downstream."""
    data = read_regular(path, SOURCE_LIMIT)
    magic = data[:8]
    for kind in BINARY:
        if magic == kind.encode("ascii"):
            return {"profile": kind, "bytes": len(data), "validation": "header"}
    if len(data) <= 1 << 20:
        try:
            obj = json.loads(data)
        except (ValueError, UnicodeError, RecursionError):
            pass
        else:
            if type(obj) is dict and obj.get("format") == CATALOG:
                return {"profile": CATALOG, "bytes": len(data), "validation": "format_tag"}
    raise ValueError("unknown MRG profile")


def _expected(source, profiles):
    actual = identify(source)["profile"]
    if actual not in profiles:
        raise ValueError(f"profile {actual} is incompatible with this command")
    return actual


def _invoke(command, *, cwd=None, frame=None, timeout=150):
    try:
        result = subprocess.run(command, input=frame, capture_output=True, cwd=cwd,
                                env={} if frame is not None else None, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise MRGError(str(error)) from error
    if result.returncode:
        detail = result.stderr.decode("utf8", errors="replace").strip()
        if not detail:
            detail = result.stdout.decode("utf8", errors="replace").strip()
        raise MRGError(detail or f"profile command exited with {result.returncode}",
                       result.returncode if result.returncode > 0 else 1)
    return result.stdout


def _shaped(kind, shape):
    if kind == "MRGM0001":
        if shape is None or len(shape) != 3 or any(type(d) is not int or not 1 <= d <= 1024 for d in shape):
            raise ValueError("matrix multiplication requires shape M K N in 1..1024")
        return list(map(str, shape))
    if shape is not None:
        raise ValueError("vector profiles infer length from input files")
    return []


class Client:
    def __init__(self, root=None):
        self.root = ROOT if root is None else Path(root).resolve()

    def verify_tree(self):
        return _invoke(["bash", self.root / "tests/verify.sh"], cwd=self.root).decode().strip()

    def compile(self, source, output):
        _expected(source, ("MRGE0001",))
        return _invoke([self.root / "backends/cpu/mrg", "compile", Path(source).absolute(),
                        Path(output).absolute()]).decode().strip()

    def evaluate_cpu(self, source, first, second, fuel):
        frame = CPU_INPUT.pack(*map(unsigned, (first, second, fuel)))
        with TemporaryDirectory(prefix="mrg-sdk-eval-") as directory:
            artifact = Path(directory) / "candidate.elf"
            self.compile(source, artifact)
            data = _invoke([artifact], cwd=directory, frame=frame, timeout=3)
        if len(data) != PAIR.size:
            raise MRGError("invalid response from the audited CPU program")
        return PAIR.unpack(data)

    def run_data(self, source, inputs, output, *, shape=None, backend="auto", repeat=1):
        kind = _expected(source, GPU_ROUTES)
        dims = _shaped(kind, shape)
        entry, arity = GPU_ROUTES[kind]
        paths = [Path(item).absolute() for item in inputs]
        if len(paths) != arity:
            raise ValueError(f"{kind} requires {arity} input files")
        src, dest = Path(source).absolute(), Path(output).absolute()
        if backend in ("auto", "cpu"):
            entry = [self.root / "backends/heterogeneous/mrg"]
            if kind == "MRGR0001" and backend == "auto":
                entry = [sys.executable, "-B", self.root / "sdk/mrg_sdk/reduction_auto.py"]
            cmd = [*entry, "run", src, dest, *paths, "--repeat", str(repeat)]
            if dims:
                cmd += ["--shape", *dims]
            if backend == "cpu":
                cmd.append("--cpu")
            return json.loads(_invoke(cmd))
        if backend not in ("software", "integrated", "discrete") or repeat != 1:
            raise ValueError("explicit Vulkan backends run one request")
        if kind == "MRGR0001" and backend == "discrete":
            entry = "backends/gpu/reduction_auto/mrg"
        cmd = [self.root / entry, "run", src, *dims, *paths, dest, "--device", backend]
        return {"backend": backend, "detail": _invoke(cmd).decode().strip()}

    def plan(self, source, *, length=None, shape=None, repeat=1):
        kind = _expected(source, GPU_ROUTES)
        dims = _shaped(kind, shape)
        if (dims and length is not None) or (not dims and type(length) is not int):
            raise ValueError("use length for vectors and shape for matrices")
        cmd = [self.root / "backends/heterogeneous/mrg", "plan", Path(source).absolute(), "--repeat", str(repeat)]
        cmd += ["--shape", *dims] if dims else ["--length", str(length)]
        return json.loads(_invoke(cmd))

    def inspect_catalog(self, source):
        _expected(source, (CATALOG,))
        return json.loads(_invoke([self.root / "engine/components/mrg-components",
                                   Path(source).absolute(), "inspect"]))

    def run_component(self, source, entry, values, *, grants, fuel):
        _expected(source, (CATALOG,))
        cmd = [self.root / "engine/components/mrg-components", Path(source).absolute(),
               "run", entry, *(json.dumps(value) for value in values), "--fuel", str(fuel)]
        for grant in grants:
            cmd += ["--grant", grant]
        return json.loads(_invoke(cmd))

    def author_schema(self, task):
        return json.loads(_invoke([self.root / "engine/component_authoring/mrg-author",
                                   "schema", Path(task).absolute()]))

    def build_component(self, task, source, proposal, *, mode="structured", repair=False):
        _expected(source, (CATALOG,))
        cmd = [self.root / "engine/component_authoring/mrg-author", "build", Path(task).absolute(),
               Path(source).absolute(), "--mode", mode]
        if repair:
            cmd.append("--repair")
        return json.loads(_invoke(cmd, frame=proposal.encode("utf8")))

    def inspect_regions(self, source, layout):
        from .native_regions import inspect_regions

        return inspect_regions(source, layout)

    def build_region(self, source, layout, proposal, output, *, allowed):
        from .native_regions import build_region

        return build_region(source, layout, proposal, output, allowed, self.compile)

    def open_window(self, source, *, database=None, quote_source=None):
        kind = _expected(source, DESKTOP)
        if (kind == "MRGADM01") != (database is not None):
            raise ValueError("a database path is required only for MRGADM01")
        if quote_source is not None:
            if kind != "MRGADM01":
                raise ValueError("a native quote source requires MRGADM01")
            with TemporaryDirectory(prefix="mrg-admin-quote-") as directory:
                elf = Path(directory) / "quote.elf"
                self.compile(quote_source, elf)
                _invoke([self.root / "engine/admin_native/mrg-admin-native", Path(source).absolute(),
                         "--db", Path(database).absolute(), "--elf", elf], timeout=None)
            return
        cmd = [self.root / DESKTOP[kind], Path(source).absolute()]
        if database is not None:
            cmd += ["--db", Path(database).absolute()]
        _invoke(cmd, timeout=None)
