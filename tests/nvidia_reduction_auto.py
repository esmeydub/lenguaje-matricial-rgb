"""NVIDIA reduction isolation, bounded child execution and atomic output."""
import argparse
import os
from pathlib import Path
from struct import pack, unpack
from subprocess import CompletedProcess, run
import sys
from tempfile import TemporaryDirectory
from time import monotonic
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backends/gpu/reduction_auto"
SOURCE = ROOT / "examples/mrg_gpu/reducir_suma.mrg"
sys.path.insert(0, str(BACKEND))
from launcher import OVERRIDES, TimedOut, bounded, execute, isolated_environment, manifests


def status(code=0, stderr=b""):
    return CompletedProcess([], code, b"", stderr)


def selection(work):
    system = work / "vulkan/icd.d"
    system.mkdir(parents=True)
    good = system / "nvidia_real.json"
    good.write_text('{"ICD":{"library_path":"libGLX_nvidia.so.0"}}')
    (system / "nvidia_amd.json").write_text('{"ICD":{"library_path":"libvulkan_radeon.so"}}')
    (system / "nvidia_invalid.json").write_text("{")
    env = {"XDG_DATA_DIRS": str(work)}
    assert good in manifests(env)
    calls = []

    def driver_probe(command, child, seconds):
        calls.append((command, child, seconds))
        return status()

    with patch("launcher.manifests", return_value=iter((good,))):
        child, found = isolated_environment(env, "gpu", work, driver_probe)
    assert found == good and child["VK_DRIVER_FILES"] == str(good) and "VK_DRIVER_FILES" not in env
    assert [c[2] for c in calls] == [20, 5]
    for key in OVERRIDES:
        explicit = {key: ""}
        assert isolated_environment(explicit, "discrete", work, driver_probe) == (explicit, None)
    for kind in ("software", "integrated"):
        assert isolated_environment(env, kind, work, driver_probe) == (env, None)
    with patch("launcher.manifests", return_value=iter((good,))):
        assert isolated_environment(env, "gpu", work, lambda cmd, *_: status(0 if cmd[0] == "gcc" else 77)) == (
            env, None)
    assert len(calls) == 2


def execution(work):
    destination = work / "out.bin"
    args = SimpleNamespace(device="gpu", mode="run", source=SOURCE, vector=work/"in.u32", output=destination)
    steps = []

    def fake(command, env, timeout):
        assert command[-1] == "discrete" and timeout == 25
        target = command[4]
        assert target != destination and not target.exists()
        target.write_bytes(b"partial" if not steps else pack("<QI", 60, 0))
        steps.append(command)
        if len(steps) == 1:
            raise TimedOut("synthetic timeout")
        return status()

    with patch("launcher.isolated_environment", side_effect=lambda env, *_: (env, Path("nvidia_icd.json"))):
        result, selected = execute(args, {}, fake)
    assert selected.name == "nvidia_icd.json" and len(steps) == 2 and result.returncode == 0
    assert unpack("<QI", destination.read_bytes()) == (60, 0)
    try:
        execute(args, {}, fake)
    except FileExistsError:
        pass
    else:
        raise AssertionError("overwrote authorized output")

    destination.unlink()
    left = []

    def fail(command, *_):
        left.append(command)
        return status(1, b"vkCreateDevice failed: VkResult -4")

    with patch("launcher.isolated_environment", side_effect=lambda env, *_: (env, Path("nvidia_icd.json"))):
        result, _ = execute(args, {}, fail)
    assert not destination.exists() and result.returncode == 1 and len(left) == 2

    before = monotonic()
    script = "import subprocess,sys,time; subprocess.Popen([sys.executable,'-c','import time; time.sleep(30)']); time.sleep(30)"
    try:
        bounded([sys.executable, "-c", script], os.environ, .2)
    except TimedOut:
        assert monotonic() - before < 3
    else:
        raise AssertionError("missing process group deadline")


def gpu(work, count, device):
    env = {k: v for k, v in os.environ.items() if k not in OVERRIDES and k != "NODEVICE_SELECT"}
    vector = work / "in.u32"
    for index in range(count):
        n = (0, 1, 3, 255, 256, 257, 513, 65537)[index % 8]
        values = [i & 255 for i in range(n)]
        if n and index % 4 == 3:
            values[n // 2] = 0xffffffff
        vector.write_bytes(pack(f"<{n}I", *values))
        out = work / f"test-{index}.bin"
        command = [BACKEND / "mrg", "run", SOURCE, vector, out]
        if device == "software":
            command += ["--device", "software"]
        elif index % 2:
            command += ["--device", "discrete"]
        got = run(command, env=env, capture_output=True, text=True, timeout=55)
        assert got.returncode == 0, got.stderr
        if device == "nvidia" and n:
            assert "MRG_REDUCTION_ICD:" in got.stderr and "nvidia" in got.stderr.lower(), got.stderr
        expected = (0, 3) if 0xffffffff in values else (sum(values), 0)
        assert unpack("<QI", out.read_bytes()) == expected
    print(f"MRG_REDUCTION_AUTO_HARDWARE: PASS device={device} cases={count}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--device", choices=("nvidia", "software"))
    parser.add_argument("--count", type=int, default=7, choices=range(1, 31))
    args = parser.parse_args()
    with TemporaryDirectory(prefix="mrg-reduction-auto-test-") as folder:
        directory = Path(folder)
        selection(directory)
        execution(directory)
        if args.device:
            gpu(directory, args.count, args.device)
    print("MRG_REDUCTION_AUTO_CONTRACTS: PASS")
