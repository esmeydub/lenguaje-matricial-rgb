"""Compare the four implementations on the same inputs and H5 clock."""
from struct import pack

from h4e.reference import evaluate
from h5.corpus import measured_vectors
from h5.differential import batch_answers
from h5.measure import signature, summary
from h5.tools import HERE, call, kernel_runners, meter, native_object


def runners(work, clock, baseline_images, optimized_image):
    paths = kernel_runners(work, clock, baseline_images)
    opt_dir = work / "optimized-runner"
    opt_dir.mkdir()
    body = native_object(opt_dir, {**baseline_images, "entry-3": optimized_image})
    opt = opt_dir / "runner"
    call(["gcc", "-std=c11", "-O3", "-march=native", "-Wall", "-Wextra", "-Werror",
          HERE / "kernel.c", body, "-o", opt])
    return {"baseline": paths["mrg"], "optimized": opt, "c": paths["c"], "rust": paths["rust"]}


def order(keys, round_number):
    offset = round_number % len(keys)
    return keys[offset:] + keys[:offset]


def run(work, clock, source, executables, paths):
    keys = tuple(paths)
    assert set(executables) == set(keys)
    report = {}
    for profile in ("success", "mixed"):
        inputs = tuple(measured_vectors("loop", profile, 512))
        expected = tuple(value | status << 32
                         for value, status in (evaluate(source, *args) for args in inputs))
        packed = b"".join(pack("<III", *triple) for triple in inputs)
        for path in paths.values():
            assert batch_answers(path, "loop", packed) == expected
        in_path, out_path = work / "measure.in", work / "measure.out"
        batch = {key: [] for key in keys}
        batch_rss = {key: [] for key in keys}
        in_path.write_bytes(packed)
        repeats = 8
        check = signature(expected, repeats)
        for block in range(8):
            for key in order(keys, block):
                _, rss = meter(clock, [paths[key], "loop", repeats, 16], in_path, out_path)
                lines = [line.split() for line in out_path.read_text().splitlines()]
                assert len(lines) == 16
                for duration, digest in lines:
                    assert int(digest, 16) == check
                    batch[key].append(int(duration))
                batch_rss[key].append(rss)

        launched = {key: [] for key in keys}
        launched_rss = {key: [] for key in keys}
        for i, args in enumerate(measured_vectors("loop", profile, 128)):
            in_path.write_bytes(pack("<III", *args))
            result = pack("<II", *evaluate(source, *args))
            for key in order(keys, i):
                ns, rss = meter(clock, [executables[key]], in_path, out_path)
                assert out_path.read_bytes() == result
                launched[key].append(ns)
                launched_rss[key].append(rss)

        report[profile] = dict(
            rows=len(inputs), repeats=repeats, successes=sum(value >> 32 == 0 for value in expected),
            batch={
                key: dict(samples_ns=batch[key], rss_kib=batch_rss[key],
                          ns_per_operation=summary([n / (len(inputs) * repeats) for n in batch[key]]))
                for key in keys
            },
            process={
                key: dict(samples_ns=launched[key], rss_kib=launched_rss[key],
                          latency_ns=summary(launched[key]))
                for key in keys
            },
        )
    return report
