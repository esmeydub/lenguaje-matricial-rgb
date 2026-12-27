"""Exercise complete input/output frames against the independent H4-E oracle."""
from collections import Counter
from hashlib import sha256
from struct import pack, unpack
import subprocess

from h4e.reference import evaluate
from h4e.wire import read


def differential(source, executables, vectors):
    reference = read(source)
    statuses = Counter()
    digest = sha256()
    count = 0
    for args in vectors:
        expected = evaluate(reference, *args)
        frame = pack("<III", *args)
        expected_bytes = pack("<II", *expected)
        for name, executable in executables.items():
            run = subprocess.run([executable], input=frame, capture_output=True,
                                 check=False, timeout=3, env={})
            if (run.returncode, run.stdout, run.stderr) != (0, expected_bytes, b""):
                raise AssertionError(f"{source.name} {name} {args}: expected {expected}, "
                                     f"observed status={run.returncode} stdout={run.stdout.hex()} "
                                     f"stderr={run.stderr!r}")
        statuses[expected[1]] += 1
        digest.update(frame + expected_bytes)
        count += 1
    return dict(vectors=count, executions=count * len(executables),
                statuses=dict(sorted(statuses.items())), sha256=digest.hexdigest())


def malformed(executables):
    count = 0
    for executable in executables.values():
        for length in (0, 1, 4, 8, 11):
            run = subprocess.run([executable], input=bytes(length),
                                 capture_output=True, check=False, timeout=3, env={})
            assert (run.returncode, run.stdout, run.stderr) == (111, b"", b"")
            count += 1
    return count


def batch_answers(runner, name, inputs):
    result = subprocess.run([runner, name, "1", "0"], input=inputs,
                            capture_output=True, check=True, timeout=15)
    expected_count = len(inputs) // 12
    assert len(result.stdout) == expected_count * 8 and not result.stderr
    return tuple(unpack("<Q", result.stdout[i:i + 8])[0] for i in range(0, expected_count * 8, 8))
