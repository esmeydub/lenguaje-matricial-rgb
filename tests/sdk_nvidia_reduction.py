"""Exercise automatic NVIDIA reduction through the SDK's public command."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sdk"))
from mrg_sdk import Client, read_reduction, write_u32

SOURCE = ROOT / "examples/mrg_gpu/reducir_suma.mrg"
OVERRIDES = {"VK_DRIVER_FILES", "VK_ICD_FILENAMES", "VK_ADD_DRIVER_FILES",
             "VK_LOADER_DRIVERS_SELECT", "VK_LOADER_DRIVERS_DISABLE", "NODEVICE_SELECT"}


def routing(work):
    client = Client()
    words, out = work / "input.u32", work / "total.bin"
    with patch("mrg_sdk.client._invoke", return_value=b"ok") as invoke:
        assert client.run_data(SOURCE, [words], out, backend="discrete") == {
            "backend": "discrete", "detail": "ok",
        }
        invoke.assert_called_once_with([
            ROOT / "backends/gpu/reduction_auto/mrg", "run", SOURCE, words, out, "--device", "discrete",
        ])
        for backend in ("software", "integrated"):
            client.run_data(SOURCE, [words], out, backend=backend)
            assert invoke.call_args.args[0][0] == ROOT / "backends/gpu/reduction/mrg"

        vector = SOURCE.with_name("suma_vectores.mrg")
        client.run_data(vector, [words, words], out, backend="discrete")
        assert invoke.call_args.args[0][0] == ROOT / "backends/gpu/mrg"

        invoke.return_value = b'{"backend":"cpu"}'
        client.run_data(SOURCE, [words], out, backend="auto", repeat=2)
        assert invoke.call_args.args[0] == [
            sys.executable, "-B", ROOT / "sdk/mrg_sdk/reduction_auto.py", "run", SOURCE, out, words,
            "--repeat", "2",
        ]
        client.run_data(SOURCE, [words], out, backend="cpu", repeat=2)
        assert invoke.call_args.args[0][0] == ROOT / "backends/heterogeneous/mrg"
        assert invoke.call_args.args[0][-1] == "--cpu"
        client.run_data(vector, [words, words], out, backend="auto")
        assert invoke.call_args.args[0][0] == ROOT / "backends/heterogeneous/mrg"


def run_cli(work, backend):
    env = {key: value for key, value in os.environ.items() if key not in OVERRIDES}
    shutil.copyfile(SOURCE, work / "sum.mrg")

    def invoke(vector, output):
        command = [ROOT / "sdk/mrg", "data-run", "sum.mrg", output, vector, "--backend", backend]
        return subprocess.run(command, cwd=work, env=env, capture_output=True, text=True, timeout=150)

    cases = [([], (0, 0)), (list(range(513)), (131328, 0)), ([0xffffffff], (0, 3))]
    for index, (values, expected) in enumerate(cases):
        vector, output = f"input-{index}.u32", f"output-{index}.bin"
        write_u32(work / vector, values)
        run = invoke(vector, output)
        assert run.returncode == 0, run.stderr
        assert json.loads(run.stdout)["backend"] == backend
        assert read_reduction(work / output) == expected
        run = invoke(vector, output)
        assert run.returncode != 0 and read_reduction(work / output) == expected

    (work / "malformed.u32").write_bytes(b"\x00")
    run = invoke("malformed.u32", "rejected.bin")
    assert run.returncode != 0 and not (work / "rejected.bin").exists()
    print(f"MRG_SDK_REDUCTION_CLI: PASS backend={backend} cases={len(cases)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--backend", choices=("software", "discrete"))
    args = parser.parse_args()
    with TemporaryDirectory(prefix="mrg-sdk-reduction-") as directory:
        work = Path(directory)
        routing(work)
        if args.backend:
            run_cli(work, args.backend)
    print("MRG_SDK_REDUCTION_ROUTING: PASS")
