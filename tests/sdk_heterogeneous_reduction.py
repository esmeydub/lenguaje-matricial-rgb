"""Test NVIDIA ICD isolation after the heterogeneous selector chooses GPU."""
import argparse
from contextlib import redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import Mock, patch


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sdk"))
from mrg_sdk import Client, read_reduction, write_u32
from mrg_sdk import reduction_auto as adapter

SOURCE = ROOT / "examples/mrg_gpu/reducir_suma.mrg"


def plans(work):
    selected = {"backend": "discrete", "estimates": [{"kind": "discrete", "fingerprint": ["NVIDIA test", 42]}]}
    manifest = work / "nvidia_icd.json"
    env = {"VK_DRIVER_FILES": str(manifest)}
    with (
        patch.object(adapter, "isolated_environment", return_value=(env, manifest)) as isolate,
        patch.object(adapter, "bounded") as probe,
    ):
        probe.return_value = subprocess.CompletedProcess([], 0, b"NVIDIA test\n42\n")
        assert adapter.nvidia_environment(work, selected, {}) == env
        probe.assert_called_once_with([work / "probe", "discrete"], env, 5)
        scratch = isolate.call_args.args[2]
        assert scratch.parent == work and not scratch.exists()
        probe.return_value = subprocess.CompletedProcess([], 0, b"NVIDIA test\n43\n")
        assert adapter.nvidia_environment(work, selected, {}) is None
        isolate.return_value = ({}, None)
        assert adapter.nvidia_environment(work, selected, {}) is None
        for key in adapter.OVERRIDES:
            assert adapter.nvidia_environment(work, selected, {key: ""}) is None
        assert isolate.call_count == 3 and probe.call_count == 2

    stable = SimpleNamespace(call=Mock())
    original_call = stable.call

    def execute(workspace, operation, directory, c_source, shader, request, paths, plan, cpu_only):
        stable.call(["gcc"])
        return stable.call([workspace / "runner"], text=True)

    stable.execute = execute
    adapter.install(stable)
    args = (work, "reduction", work, "", "", None, ())
    with (
        patch.object(adapter, "nvidia_environment", return_value=env) as isolate,
        patch.object(adapter.subprocess, "run", return_value="isolated") as run,
    ):
        assert stable.execute(*args, selected) == "isolated"
        run.assert_called_once_with([work / "runner"], check=True, timeout=adapter.LIMITS["run"],
                                    env=env, text=True)
        original_call.assert_called_once_with(["gcc"])
        run.side_effect = subprocess.TimeoutExpired([work / "runner"], 25)
        try:
            stable.execute(*args, selected)
        except subprocess.TimeoutExpired:
            pass
        else:
            raise AssertionError("Vulkan timeout did not reach the stable fallback")
        assert stable.call is original_call
        for backend in ("cpu", "integrated"):
            stable.execute(*args, {"backend": backend})
        stable.execute(*args, selected, cpu_only=True)
        assert isolate.call_count == run.call_count == 2


def hardware(work):
    words = work / "hardware.u32"
    write_u32(words, range(513))
    cpu = work / "cpu.bin"
    Client().run_data(SOURCE, [words], cpu, backend="cpu", repeat=3)
    assert read_reduction(cpu) == (131328, 0)
    stable = adapter.load_backend()
    adapter.install(stable)
    choose = stable.choose

    def choose_gpu(request, repeats, cpu_model, budget, detected):
        estimation = choose(request, repeats, cpu_model, budget, detected)
        devices = detected()
        assert "discrete" in devices and "NVIDIA" in devices["discrete"][0], devices
        estimation.update(backend="discrete", reason="test_gpu")
        entry = next(item for item in estimation["estimates"] if item["kind"] == "discrete")
        entry["fingerprint"] = devices["discrete"]
        return estimation

    stable.choose = choose_gpu
    actual_run = subprocess.run
    attempts = []
    fail_gpu = False

    def observe(command, **kwargs):
        if "env" in kwargs and Path(command[0]).name == "runner":
            manifest = Path(kwargs["env"]["VK_DRIVER_FILES"])
            assert "nvidia" in manifest.name.lower()
            attempts.append(manifest.name)
            if fail_gpu:
                raise subprocess.TimeoutExpired(command, kwargs["timeout"])
        return actual_run(command, **kwargs)

    def invoke(name):
        result = work / name
        stdout = StringIO()
        argv = ["mrg", "run", str(SOURCE), str(result), str(words), "--repeat", "3"]
        with patch.object(sys, "argv", argv), redirect_stdout(stdout):
            stable.main()
        assert result.read_bytes() == cpu.read_bytes()
        return json.loads(stdout.getvalue())

    env = {key: value for key, value in os.environ.items() if key not in {*adapter.OVERRIDES, "NODEVICE_SELECT"}}
    with patch.dict(os.environ, env, clear=True), patch.object(subprocess, "run", side_effect=observe):
        gpu = invoke("gpu.bin")
        fail_gpu = True
        fallback = invoke("fallback.bin")
    assert gpu["backend"] == "discrete" and gpu["repetitions"] == 3 and gpu["timing"]["kernel_ns"] > 0, gpu
    assert fallback["backend"] == "cpu" and fallback["failed_gpu"] == "discrete", fallback
    assert fallback["reason"] == "gpu_execution_failed" and fallback["repetitions"] == 3
    assert len(attempts) == 2
    print(f"MRG_SDK_AUTO_NVIDIA: PASS icd={attempts[0]} repetitions=3 fallback=cpu")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--nvidia", action="store_true")
    args = parser.parse_args()
    with TemporaryDirectory(prefix="mrg-sdk-hetero-test-") as directory:
        work = Path(directory)
        plans(work)
        if args.nvidia:
            hardware(work)
    print("MRG_SDK_AUTO_REDUCTION_CONTRACTS: PASS")
