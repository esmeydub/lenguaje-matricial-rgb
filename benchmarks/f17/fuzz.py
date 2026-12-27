"""Deterministic, bounded robustness campaign for local MRG parsers."""
import argparse
from dataclasses import asdict, dataclass
import importlib.util
import json
import os
from pathlib import Path
import platform
from random import Random
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from zlib import crc32

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "benchmarks"), str(ROOT / "engine/component_authoring"),
                str(ROOT / "engine/admin_f16"), str(ROOT / "engine/ui_demo")]
from authoring import assemble, load_task
from bundle import load as read_ui
from h4e.elf import parse as read_elf
from h4e.verify_code import audit
from h4e.wire import read as read_wire
from link import link, read as read_catalog
from package import load as read_admin
from system import System

SEED = 170019
EXAMPLES = ROOT / "examples"


@dataclass
class Counts:
    accepted: int = 0
    rejected: int = 0
    unexpected: int = 0
    timeouts: int = 0


def mutate(original, rng, index, checksum=False):
    if index % 16 == 0:
        return original
    action = rng.randrange(6)
    position = rng.randrange(len(original))
    if action == 0:
        return original[:position]
    if action == 1:
        return original + rng.randbytes(rng.randrange(1, 9))
    if action == 2:
        return rng.randbytes(rng.randrange(0, len(original) + 1))
    data = bytearray(original)
    if checksum and action in (4, 5):
        position = rng.randrange(len(original) - 4)
    data[position] ^= 1 << rng.randrange(8)
    if action == 5:
        data[rng.randrange(len(data) - (4 if checksum else 0))] ^= 1 << rng.randrange(8)
    if checksum and action in (4, 5):
        data[-4:] = crc32(data[:-4]).to_bytes(4, "little")
    return bytes(data)


def gpu_reader(folder, name):
    spec = importlib.util.spec_from_file_location("fuzz_" + name, folder / "profile.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module.decode


def run_parser(reader, seeds, work, label, count, checksum=False, raw_data=False):
    rng = Random(f"{SEED}:{label}")
    state = Counts()
    failures = {}
    path = work / "sample"
    for i in range(count):
        blob = mutate(seeds[i % len(seeds)], rng, i, checksum)
        try:
            if raw_data:
                reader(blob)
            else:
                path.write_bytes(blob)
                reader(path)
        except (ValueError, UnicodeError) as error:
            if i % 16 == 0:
                raise AssertionError(f"{label}: approved seed failed") from error
            state.rejected += 1
        except Exception as error:
            state.unexpected += 1
            key = type(error).__name__
            failures[key] = failures.get(key, 0) + 1
        else:
            state.accepted += 1
    return dict(**asdict(state), failure_types=failures)


def native(work, count):
    for directory in ("engine", "backends"):
        shutil.copytree(ROOT / directory, work / directory)
    target = work / "target"
    env = {**os.environ, "CARGO_TARGET_DIR": str(target), "RUSTFLAGS": "-Dunsafe-code"}
    subprocess.run(["cargo", "build", "--locked", "--offline", "--release", "--quiet",
                    "--manifest-path", work / "backends/cpu/Cargo.toml", "--example", "b016h4e",
                    "--bin", "mrg-cpu-candidate"], env=env, check=True, timeout=120)
    compilers = (("native_h4e", target / "release/examples/b016h4e"),
                 ("native_cpu", target / "release/mrg-cpu-candidate"))
    fixtures = work / "fixtures"
    fixtures.mkdir()
    subprocess.run([compilers[0][1], "fixtures", fixtures], cwd=work, env=env, check=True, timeout=20)
    seeds = tuple(file.read_bytes() for file in sorted(fixtures.glob("*.mrg")))
    if len(seeds) < 2:
        raise AssertionError("native fixtures are missing")
    observations = {}
    for label, binary in compilers:
        rng = Random(f"{SEED}:native")
        state = Counts()
        failures = {}
        source, output = work / "fuzz.mrg", work / "fuzz.elf"
        for i in range(count):
            source.write_bytes(mutate(seeds[i % len(seeds)], rng, i, checksum=True))
            output.unlink(missing_ok=True)
            command = [binary, "compile", source, output] if label == "native_h4e" else [binary, source, output]
            try:
                completed = subprocess.run(command, cwd=work, capture_output=True, env={**env, "LC_ALL": "C"},
                                           timeout=5)
            except subprocess.TimeoutExpired:
                state.timeouts += 1
                continue
            if (completed.returncode == 1 and not output.exists() and
                    (completed.stderr.startswith(b"MRGE:") or completed.stderr.startswith(b"IR:"))):
                if i % 16 == 0:
                    raise AssertionError(f"{label}: approved example rejected")
                state.rejected += 1
            elif completed.returncode == 0 and output.exists() and not output.stat().st_mode & 0o111:
                try:
                    read_elf(output.read_bytes())
                except ValueError:
                    failures["invalid_elf_structure"] = failures.get("invalid_elf_structure", 0) + 1
                    state.unexpected += 1
                else:
                    state.accepted += 1
            else:
                key = "signal" if completed.returncode < 0 else "unexpected_exit_or_output"
                failures[key] = failures.get(key, 0) + 1
                state.unexpected += 1
        observations[label] = dict(**asdict(state), failure_types=failures, seeds=len(seeds))
    return observations


def authoring_profile():
    folder = EXAMPLES / "mrg_component_authoring/extra"
    base = read_catalog(EXAMPLES / "mrg_components/cotizador.json")
    task = load_task(folder / "task.json")

    def parse(data, mode):
        candidate, _, diagnostic, _ = assemble(data.decode("utf-8"), mode, task, base, True)
        if diagnostic:
            raise ValueError(diagnostic.code)
        return candidate

    return [
        ("author_json", lambda b: parse(b, "structured"), folder / "structured.json"),
        ("author_text", lambda b: parse(b, "textual"), folder / "textual.py"),
    ]


def experiment(work, count, native_count):
    base = EXAMPLES / "mrg_h4e"
    elf = (base / "despacho.elf").read_bytes()
    audit(read_elf(elf), read_wire(base / "despacho.mrg"))
    profiles = [
        ("wire_h4e", read_wire, base / "despacho.mrg", True, False),
        ("elf_structure", read_elf, base / "despacho.elf", False, True),
        ("ui_bundle", read_ui, EXAMPLES / "mrg_ui/cotizador.mrg", True, False),
        ("admin_bundle", read_admin, EXAMPLES / "mrg_admin/sistema.mrg", True, False),
        ("components", lambda p: System(link(read_catalog(p))), EXAMPLES / "mrg_components/cotizador.json",
         False, False),
    ]
    gpu = ROOT / "backends/gpu"
    for kind, folder, file in (("vector", gpu, "suma_vectores.mrg"), ("reduction", gpu / "reduction",
                                "reducir_suma.mrg"), ("matmul", gpu / "matmul", "multiplicar_matrices.mrg")):
        profiles.append((f"gpu_{kind}", gpu_reader(folder, kind), EXAMPLES / "mrg_gpu" / file, True, False))
    profiles.extend((label, fn, file, False, True) for label, fn, file in authoring_profile())
    targets = {label: run_parser(fn, (file.read_bytes(),), work, label, count, crc, raw)
               for label, fn, file, crc, raw in profiles}
    if native_count:
        targets.update(native(work, native_count))
    return dict(seed=SEED, samples_per_parser=count, samples_per_native=native_count,
                platform=platform.platform(), python=platform.python_version(), targets=targets)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--count", type=int, default=512)
    parser.add_argument("--native", type=int, default=256)
    parser.add_argument("--record", type=Path)
    args = parser.parse_args()
    if not 16 <= args.count <= 4096 or not 0 <= args.native <= 1024:
        parser.error("campaign size outside bounds")
    with TemporaryDirectory(prefix="mrg-f17-fuzz-") as folder:
        report = experiment(Path(folder), args.count, args.native)
    if args.record:
        with args.record.open("x", encoding="utf8") as output:
            json.dump(report, output, indent=2, sort_keys=True)
            output.write("\n")
    for key, values in report["targets"].items():
        print(f"F17_FUZZ: {key} {json.dumps(values, sort_keys=True)}")
    failures = sum(v["unexpected"] + v["timeouts"] for v in report["targets"].values())
    print(f"F17_FUZZ: {'REVIEW' if failures else 'PASS'} findings={failures}")
    return bool(failures)


if __name__ == "__main__":
    sys.exit(main())
