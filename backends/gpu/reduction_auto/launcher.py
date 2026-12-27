"""Automatic ICD isolation for the stable MRGR Vulkan runner."""
from contextlib import ExitStack
import fnmatch
from itertools import islice
import json
import os
from pathlib import Path
import signal
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
STABLE = HERE.parent / "reduction" / "mrg"
OVERRIDES = ("VK_DRIVER_FILES", "VK_ICD_FILENAMES", "VK_ADD_DRIVER_FILES",
             "VK_LOADER_DRIVERS_SELECT", "VK_LOADER_DRIVERS_DISABLE")
LIMITS = dict(run=25, verify=65, bench=135)


class TimedOut(Exception):
    """A child process exceeded the wall-clock limit."""


def bounded(command, env, seconds):
    # The stable CLI starts a second process for Vulkan. Own that group so a
    # stuck driver cannot leave its worker running after the CLI deadline.
    process = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE, env=env, start_new_session=True)
    try:
        out, err = process.communicate(timeout=seconds)
    except subprocess.TimeoutExpired as error:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        try:
            process.communicate(timeout=2)
        except subprocess.TimeoutExpired:
            # A kernel-blocked child cannot be joined before it unblocks.
            pass
        raise TimedOut(f"Vulkan process exceeded {seconds} s") from error
    finally:
        process.stdout.close()
        process.stderr.close()
    return subprocess.CompletedProcess(command, process.returncode, out, err)


def lookup_directories(env):
    home = Path(env.get("HOME") or Path.home())
    config = [env.get("XDG_CONFIG_HOME") or home / ".config",
              *(env.get("XDG_CONFIG_DIRS") or "/etc/xdg").split(os.pathsep), "/etc"]
    data = [env.get("XDG_DATA_HOME") or home / ".local/share",
            *(env.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share").split(os.pathsep)]
    return tuple(dict.fromkeys(Path(p) / "vulkan/icd.d" for p in config + data if Path(p).is_absolute()))


def manifests(env):
    seen = set()
    for directory in lookup_directories(env):
        for file in sorted(directory.glob("*.json")):
            if not fnmatch.fnmatchcase(file.name.lower(), "*nvidia*.json"):
                continue
            try:
                if not file.is_file() or file.stat().st_size > 65536:
                    continue
                data = json.loads(file.read_bytes())
                library = data["ICD"]["library_path"]
                real = file.resolve(strict=True)
            except (OSError, ValueError, TypeError, KeyError, RuntimeError):
                continue
            if not isinstance(library, str) or "nvidia" not in Path(library).name.lower() or real in seen:
                continue
            seen.add(real)
            # Keep the original path since relative library paths are resolved
            # by Vulkan with respect to the manifest's location.
            yield file


def isolated_environment(env, device, work, run=bounded):
    if device not in ("gpu", "discrete") or any(key in env for key in OVERRIDES):
        return env, None
    candidates = list(islice(manifests(env), 8))
    if not candidates:
        return env, None
    probe = work / "probe"
    build = run(["gcc", "-std=c11", "-O2", HERE / "probe.c", "-lvulkan", "-o", probe], env, 20)
    if build.returncode:
        raise ValueError(build.stderr.decode(errors="replace").strip() or "could not compile Vulkan probe")
    for candidate in candidates:
        child = dict(env, VK_DRIVER_FILES=str(candidate))
        try:
            result = run([probe], child, 5)
        except TimedOut:
            continue
        if result.returncode == 0:
            return child, candidate
    return env, None


def execute(args, env, run=bounded):
    with ExitStack() as resources:
        work = Path(resources.enter_context(TemporaryDirectory(prefix="mrg-reduction-auto-")))
        destination = getattr(args, "output", None) or getattr(args, "record", None)
        staged = None
        if destination:
            if os.path.lexists(destination):
                raise FileExistsError(destination)
            target_dir = resources.enter_context(TemporaryDirectory(prefix=".mrg-reduction-", dir=destination.parent))
            staged = Path(target_dir) / "result"
        requested = args.device
        child, selected = dict(env, TMPDIR=str(work)), None
        empty = args.mode == "run" and args.vector.is_file() and args.vector.stat().st_size == 0
        if not empty:
            child, selected = isolated_environment(child, requested, work, run)
        device = "discrete" if selected else requested
        command = [STABLE, args.mode, args.source, "--device", device]
        if args.mode == "run":
            command[3:3] = [args.vector, staged]
        elif staged:
            command.extend(("--record", staged))
        for attempt in range(2 if selected and args.mode == "run" else 1):
            if staged:
                staged.unlink(missing_ok=True)
            try:
                result = run(command, child, LIMITS[args.mode])
            except TimedOut:
                if attempt == 0 and selected and args.mode == "run":
                    continue
                raise
            # One retry is reserved for a device loss at Vulkan initialization.
            if (attempt == 0 and selected and args.mode == "run" and result.returncode and
                    b"vkCreateDevice" in result.stderr and b"VkResult -4" in result.stderr):
                continue
            if result.returncode == 0 and staged:
                os.link(staged, destination)
            return result, selected
        raise AssertionError("unreachable")
