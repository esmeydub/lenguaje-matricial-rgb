"""Phase 11 policy, file API and calibrated hardware comparisons."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
from random import Random
from struct import pack, unpack
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backends/heterogeneous"
EXAMPLES = ROOT / "examples/mrg_gpu"
sys.path.insert(0, str(BACKEND))
from policy import CALIBRATED_CPU, DEFAULT_MEMORY, Work, choose, predict

SOURCES = {"vector": "suma_vectores.mrg", "reduction": "reducir_suma.mrg", "matmul": "multiplicar_matrices.mrg"}


def decide(work, repeats, budget=DEFAULT_MEMORY, cpu=CALIBRATED_CPU, gpu=None):
    if gpu is None:
        gpu = {kind: predict(work, repeats, kind)["fingerprint"] for kind in ("discrete", "integrated")}
    return choose(work, repeats, cpu, budget, lambda: gpu)


def policy_cases():
    matrix = Work("matmul", (1024, 1024, 1024))
    assert decide(matrix, 1)["backend"] == "cpu"
    assert decide(matrix, 16)["backend"] == "discrete"
    amd = predict(matrix, 16, "integrated")["fingerprint"]
    assert decide(matrix, 16, gpu={"integrated": amd})["backend"] == "integrated"
    assert decide(matrix, 16, gpu={})["reason"] == "no_calibrated_gpu"
    assert decide(matrix, 16, gpu={"integrated": [amd[0], amd[1] + 1]})["reason"] == "no_calibrated_gpu"
    assert decide(matrix, 16, budget=1)["reason"] == "memory_budget"
    assert decide(matrix, 16, cpu="uncalibrated")["reason"] == "uncalibrated_cpu"
    assert decide(matrix, 16)["upload_bytes"] == 8388608
    assert decide(matrix, 16)["download_bytes"] == 4194304
    assert decide(Work("vector", (1048576,)), 64)["backend"] == "cpu"
    assert decide(Work("reduction", (4194304,)), 64)["backend"] == "cpu"
    assert decide(Work("reduction", (0,)), 1)["reason"] == "empty_input"
    small = Work("matmul", (128, 128, 128))
    assert decide(small, 64)["backend"] == "cpu"
    rect = Work("matmul", (257, 129, 513))
    assert predict(rect, 16, "integrated")["source"] == "measured"
    other = Work("matmul", (901, 768, 845))
    assert predict(other, 16, "discrete")["source"] == "interpolated"
    assert decide(other, 64)["backend"] in ("discrete", "integrated")
    high_input = predict(Work("matmul", (64, 512, 512)), 16, "discrete")
    high_output = predict(Work("matmul", (512, 64, 512)), 16, "discrete")
    assert high_input["kernel_ns"] == high_output["kernel_ns"]
    assert high_input["upload_ns"] > high_output["upload_ns"]
    assert high_output["download_ns"] > high_input["download_ns"]
    try:
        Work("matmul", (0, 1, 1))
    except ValueError:
        pass
    else:
        raise AssertionError("zero matrix dimension")


def run(operation, target, inputs, *args, reject=False, env=None):
    result = subprocess.run([BACKEND / "mrg", "run", EXAMPLES / SOURCES[operation], target, *inputs, *args],
                            capture_output=True, text=True, timeout=45, env=env)
    if reject:
        assert result.returncode == 1 and "MRG_HETERO_REJECT" in result.stderr, result
        return {}
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


def contracts(work):
    a, b = work / "a", work / "b"
    a.write_bytes(pack("<3I", 4, 0xffffff, 0x1000000))
    b.write_bytes(pack("<3I", 6, 1, 42))
    out = work / "vector"
    assert run("vector", out, [a, b])["backend"] == "cpu"
    assert unpack("<6I", out.read_bytes()) == (10, 0, 0, 1, 0, 3)
    out = work / "sum"
    assert run("reduction", out, [a])["backend"] == "cpu"
    assert unpack("<QI", out.read_bytes()) == (0, 3)
    a.write_bytes(b"")
    out = work / "empty"
    assert run("reduction", out, [a])["reason"] == "empty_input"
    assert unpack("<QI", out.read_bytes()) == (0, 0)
    a.write_bytes(pack("<6I", 1, 2, 3, 4, 5, 6))
    b.write_bytes(pack("<6I", 7, 8, 9, 10, 11, 12))
    shape = ("--shape", "2", "3", "2")
    out = work / "matrix"
    assert run("matmul", out, [a, b], *shape)["backend"] == "cpu"
    assert unpack("<4I", out.read_bytes()) == (58, 64, 139, 154)
    run("matmul", out, [a, b], *shape, reject=True)
    assert unpack("<4I", out.read_bytes()) == (58, 64, 139, 154)
    b.write_bytes(pack("<6I", 256, 8, 9, 10, 11, 12))
    failed = work / "invalid"
    run("matmul", failed, [a, b], *shape, reject=True)
    assert not failed.exists()


def campaign(directory, target, path):
    n = 1024
    rng = Random(164001)
    matrices = []
    for stem in ("left", "right"):
        file = directory / f"{stem}.u32"
        file.write_bytes(pack(f"<{n*n}I", *(rng.getrandbits(8) for _ in range(n * n))))
        matrices.append(file)
    shape = ("--shape", "1024", "1024", "1024")
    stdout = {}
    hashes = set()
    for label, args in (("single_auto", ()), ("batch_auto", ("--repeat", "16")),
                        ("batch_cpu", ("--repeat", "16", "--cpu")),
                        ("batch_low_budget", ("--repeat", "16", "--memory-mib", "1"))):
        out = directory / label
        stdout[label] = run("matmul", out, matrices, *shape, *args)
        hashes.add(sha256(out.read_bytes()).hexdigest())
    pretend = directory / "no-shader"
    pretend.mkdir()
    glslc = pretend / "glslc"
    glslc.write_text("#!/bin/sh\necho 'test shader compiler failure' >&2\nexit 1\n")
    glslc.chmod(0o700)
    env = {**os.environ, "PATH": f"{pretend}:{os.environ['PATH']}"}
    out = directory / "gpu_failure"
    stdout["gpu_failure"] = run("matmul", out, matrices, *shape, "--repeat", "16", env=env)
    hashes.add(sha256(out.read_bytes()).hexdigest())
    assert stdout["gpu_failure"]["backend"] == "cpu"
    assert stdout["gpu_failure"]["failed_gpu"] == target
    assert stdout["gpu_failure"]["reason"] == "gpu_execution_failed"
    assert "test shader compiler failure" in stdout["gpu_failure"]["gpu_error"]
    assert len(hashes) == 1
    assert stdout["single_auto"]["backend"] == "cpu"
    assert stdout["batch_auto"]["backend"] == target, stdout["batch_auto"]
    assert stdout["batch_cpu"]["reason"] == "forced_cpu"
    assert stdout["batch_low_budget"]["reason"] == "memory_budget"
    with path.open("x", encoding="utf8") as stream:
        json.dump(dict(result_sha256=hashes.pop(), requests=stdout, seed=164001), stream, indent=2, sort_keys=True)
        stream.write("\n")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--target", choices=("integrated", "discrete"))
    parser.add_argument("--record", type=Path)
    args = parser.parse_args()
    with TemporaryDirectory(prefix="mrg-heterogeneous-check-") as folder:
        directory = Path(folder)
        policy_cases()
        contracts(directory)
        print("MRG_HETERO_CONTRACTS: PASS")
        if args.target and args.record:
            campaign(directory, args.target, args.record)
            print(f"MRG_HETERO_HARDWARE: PASS target={args.target}")


if __name__ == "__main__":
    main()
