"""Adapt the stable heterogeneous runner for automatic NVIDIA reduction."""
from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_loader
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[2]
HETERO = ROOT / "backends/heterogeneous"
sys.path[:0] = [str(HETERO), str(ROOT / "backends/gpu/reduction_auto")]

from launcher import LIMITS, OVERRIDES, TimedOut, bounded, isolated_environment


def load_backend():
    loader = SourceFileLoader("mrg_heterogeneous", str(HETERO / "mrg"))
    spec = spec_from_loader(loader.name, loader)
    backend = module_from_spec(spec)
    loader.exec_module(backend)
    return backend


def nvidia_environment(workspace, plan, env):
    if any(key in env for key in OVERRIDES):
        return None
    fingerprint = next(item["fingerprint"] for item in plan["estimates"] if item["kind"] == "discrete")
    try:
        with TemporaryDirectory(prefix="nvidia-probe-", dir=workspace) as directory:
            child, selected = isolated_environment(env, "discrete", Path(directory))
        if selected is not None:
            probe = bounded([workspace / "probe", "discrete"], child, 5)
            if probe.returncode == 0 and probe.stdout.decode().splitlines() == [fingerprint[0], str(fingerprint[1])]:
                return child
    except (OSError, ValueError, TimedOut):
        # An optional driver probe must not replace the calibrated device.
        pass
    return None


def install(backend):
    execute = backend.execute
    call = backend.call

    def execute_reduction(workspace, operation, directory, c_source, shader, work, paths, plan, cpu_only=False):
        if operation != "reduction" or plan["backend"] != "discrete" or cpu_only:
            return execute(workspace, operation, directory, c_source, shader, work, paths, plan, cpu_only)
        child = nvidia_environment(workspace, plan, dict(os.environ))
        if child is None:
            return execute(workspace, operation, directory, c_source, shader, work, paths, plan, cpu_only)

        def call_with_driver(command, **kwargs):
            if command[0] == workspace / "runner":
                return subprocess.run(command, check=True, timeout=LIMITS["run"], env=child, **kwargs)
            return call(command, **kwargs)

        # The adapter is a dedicated subprocess. The fallback must see the
        # original call, even when the driver times out or returns an error.
        backend.call = call_with_driver
        try:
            return execute(workspace, operation, directory, c_source, shader, work, paths, plan, cpu_only)
        finally:
            backend.call = call

    backend.execute = execute_reduction


if __name__ == "__main__":
    backend = load_backend()
    install(backend)
    backend.main()
