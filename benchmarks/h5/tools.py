"""Build isolated controls and extract audited native kernels from their ELF."""
from pathlib import Path
import shutil
import subprocess

from h4e.elf import MAX_ELF, bounded, parse
from h4e.verify_code import audit, symbol
from h4e.wire import read

from .corpus import MATCHED

ROOT = Path(__file__).resolve().parents[2]
HERE = ROOT / "benchmarks" / "h5"
PROFILE = ROOT / "backends" / "cpu" / "examples" / "b016h4e_format"
CFLAGS = (
    "-std=c11", "-O3", "-march=native", "-ffreestanding", "-fno-pie",
    "-ffunction-sections", "-fdata-sections", "-fno-stack-protector",
    "-fno-asynchronous-unwind-tables", "-fno-unwind-tables", "-Wall", "-Wextra", "-Werror",
)
RUSTFLAGS = (
    "--edition=2021", "--crate-type=lib", "--emit=obj", "-Copt-level=3", "-Ctarget-cpu=native",
    "-Cpanic=abort", "-Crelocation-model=static", "-Ccodegen-units=1", "-Dunsafe-code",
)


def call(command, quiet=True, **kwargs):
    return subprocess.run([str(arg) for arg in command], check=True,
                          stdout=subprocess.DEVNULL if quiet else None, **kwargs)


def meter(tool, command, input_path=Path("/dev/null"), output_path=Path("/dev/null"), timeout=60):
    process = subprocess.run([str(arg) for arg in (tool, input_path, output_path, *command)],
                             check=True, stdout=subprocess.PIPE, text=True, timeout=timeout)
    time, rss = map(int, process.stdout.split())
    return time, rss


def bootstrap(work, clock):
    for directory in ("engine", "backends"):
        shutil.copytree(ROOT / directory, work / directory)
    cmd = ["env", "RUSTFLAGS=-Dunsafe-code", f"CARGO_TARGET_DIR={work / 'target'}",
           "cargo", "build", "--offline", "--locked", "--release", "--quiet", "--manifest-path",
           work / "backends/cpu/Cargo.toml", "--example", "b016h4e"]
    sample = meter(clock, cmd, timeout=90)
    return work / "target/release/examples/b016h4e", sample


def control_command(language, obj):
    if language == "c":
        return ["gcc", *CFLAGS, "-c", HERE / "control.c", "-o", obj]
    return ["rustc", *RUSTFLAGS, HERE / "control.rs", "-o", obj]


def make_starts(work):
    for kernel in MATCHED:
        start = (PROFILE / "start.S").read_text().replace("mrg_c2_ENTRY", ".Lh5_adapter")
        # Translate standard packed return values into the H4-E EAX/EDX ABI.
        adapter = (f"\n.Lh5_adapter:\n sub $8,%rsp\n call h5_{kernel}\n add $8,%rsp\n"
                   " mov %rax,%rdx\n shr $32,%rdx\n ret\n.section .note.GNU-stack,\"\",@progbits\n")
        (work / f"{kernel}-start.S").write_text(start + adapter)


def control_object(clock, language, obj):
    samples = [meter(clock, control_command(language, obj))]
    if language == "rust":
        # Bind the compiler's C-ABI exports in the isolated link step.
        raw, demangled = obj.with_suffix(".symbols"), obj.with_suffix(".demangled")
        scan = ["nm", "--defined-only", "--no-sort", "--format=posix"]
        samples += [meter(clock, [*scan, obj], output_path=raw),
                    meter(clock, [*scan, "--demangle", obj], output_path=demangled)]
        aliases = {}
        for original, display in zip(raw.read_text().splitlines(), demangled.read_text().splitlines(), strict=True):
            name = display.split()[0].split("::")
            if len(name) >= 2 and name[0] == "control" and name[1].startswith("h5_"):
                aliases[name[1]] = original.split()[0]
        assert aliases.keys() == {f"h5_{name}" for name in MATCHED}, aliases
        options = [f"--redefine-sym={original}={name}" for name, original in sorted(aliases.items())]
        samples.append(meter(clock, ["objcopy", *options, obj]))
    return samples


def control_elf(clock, work, language, kernel, out):
    body, entry = work / "control.o", work / "start.o"
    commands = [
        ["as", "--64", "-o", entry, work / f"{kernel}-start.S"],
        ["ld", "--build-id=none", "--gc-sections", "-z", "noexecstack", "-T", PROFILE / "elf.ld",
         "-o", out, entry, body],
    ]
    measurements = control_object(clock, language, body) + [meter(clock, cmd) for cmd in commands]
    return sum(t for t, _ in measurements), max(r for _, r in measurements)


def protect(image_path, source_path):
    data = bounded(image_path, MAX_ELF)
    image = parse(data)
    audit(image, read(source_path))
    # These files already came from our experimental compiler. Execute only
    # after the stable H4-E independent structural/instruction checks.
    image_path.chmod(0o700)
    return image


def native_object(work, images):
    # Relocate whole audited function groups, preserving every relative
    # displacement within each group. Only the I/O startup is discarded.
    groups = {"add": {"add": 0}, "dispatch": {"dispatch": 1},
              "entry-3": {"flow": 3, "transfer": 4, "loop": 7}}
    asm = [".text"]
    for index, (group, exports) in enumerate(groups.items()):
        image = images[group]
        first = min(address for label, (address, _) in image.symbols.items()
                    if label.startswith(("mrg_c2_", ".L0_body")))
        blob = work / f"native-{index}.bin"
        blob.write_bytes(image.code[first - image.entry:])
        label = f".Lh5_native_{index}"
        asm.extend([f"{label}:", f'.incbin "{blob}"'])
        for kernel, entry in exports.items():
            offset = symbol(image, f"mrg_c2_{entry}") - first
            assert 0 <= offset < blob.stat().st_size
            asm.extend([f".globl h5_{kernel}", f".type h5_{kernel},@function", f"h5_{kernel}:",
                        " sub $8,%rsp", f" call {label}+{offset}", " add $8,%rsp",
                        " shl $32,%rdx", " or %rdx,%rax", " ret"])
    asm.append('.section .note.GNU-stack,"",@progbits')
    source = work / "native.S"
    source.write_text("\n".join(asm) + "\n")
    out = work / "native.o"
    call(["as", "--64", "--fatal-warnings", "-o", out, source])
    return out


def kernel_runners(work, clock, images):
    bodies = {"mrg": native_object(work, images)}
    for language in ("c", "rust"):
        body = work / f"kernel-{language}.o"
        control_object(clock, language, body)
        bodies[language] = body
    runners = {}
    for language, obj in bodies.items():
        out = work / f"runner-{language}"
        call(["gcc", "-std=c11", "-O3", "-march=native", "-Wall", "-Wextra", "-Werror",
              HERE / "kernel.c", obj, "-o", out])
        runners[language] = out
    return runners


def stripped_size(path, work):
    out = work / "file.stripped"
    call(["strip", "--strip-all", "-o", out, path])
    return out.stat().st_size
