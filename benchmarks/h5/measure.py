"""Blocked timings and distributions for the B016-H5 control experiment."""
import math
from statistics import median
from struct import pack
import subprocess

from h4e.reference import evaluate
from h4e.wire import read

from .corpus import MATCHED, measured_vectors
from .differential import batch_answers
from .tools import meter

LANGUAGES = ("mrg", "c", "rust")
COMPILE_SAMPLES = 11
PROCESS_SAMPLES = 93
KERNEL_BLOCKS = 3
KERNEL_SAMPLES = 31


def order(round_number):
    offset = round_number % len(LANGUAGES)
    return LANGUAGES[offset:] + LANGUAGES[:offset]


def summary(samples):
    ordered = sorted(samples)

    def percentile(p):
        return ordered[math.ceil(p * len(ordered)) - 1]

    middle = median(ordered)
    return dict(p50=middle, p95=percentile(.95), p99=percentile(.99),
                mad=median(abs(value - middle) for value in ordered), minimum=ordered[0],
                maximum=ordered[-1], count=len(ordered))


def signature(outputs, count):
    h = 0
    for _ in range(count):
        for result in outputs:
            h = (h * 1099511628211 + result) & ((1 << 64) - 1)
    return h


def runtime(work, clock, paths, runners, sources):
    result = {}
    input_path, output_path = work / "datum", work / "runtime.out"
    for name in MATCHED:
        source = read(sources[MATCHED[name]])
        for mix in ("success", "mixed"):
            process_data = tuple(measured_vectors(name, mix, PROCESS_SAMPLES))
            batch_data = tuple(measured_vectors(name, mix, 512))
            packed = b"".join(pack("<III", *row) for row in batch_data)
            wanted = tuple(value | (status << 32)
                           for value, status in (evaluate(source, *row) for row in batch_data))
            for runner in runners.values():
                assert batch_answers(runner, name, packed) == wanted

            processes = {language: dict(ns=[], rss_kib=[]) for language in LANGUAGES}
            for args in process_data[:4]:
                input_path.write_bytes(pack("<III", *args))
                for language in LANGUAGES:
                    meter(clock, [paths[name][language]], input_path, output_path)
            for i, args in enumerate(process_data):
                input_path.write_bytes(pack("<III", *args))
                expected = pack("<II", *evaluate(source, *args))
                for language in order(i):
                    ns, rss = meter(clock, [paths[name][language]], input_path, output_path)
                    assert output_path.read_bytes() == expected
                    processes[language]["ns"].append(ns)
                    processes[language]["rss_kib"].append(rss)

            repeats = 1 if name == "loop" else 32
            expected_digest = signature(wanted, repeats)
            input_path.write_bytes(packed)
            kernels = {language: dict(batch_ns=[], rss_kib=[], launch_ns=[]) for language in LANGUAGES}
            for i in range(KERNEL_BLOCKS):
                for language in order(i):
                    elapsed, rss = meter(clock, [runners[language], name, repeats, KERNEL_SAMPLES],
                                         input_path, output_path)
                    measurements = [line.split() for line in output_path.read_text().splitlines()]
                    assert len(measurements) == KERNEL_SAMPLES
                    for duration, digest in measurements:
                        assert int(digest, 16) == expected_digest
                        kernels[language]["batch_ns"].append(int(duration))
                    kernels[language]["rss_kib"].append(rss)
                    kernels[language]["launch_ns"].append(elapsed)
            for language in LANGUAGES:
                proc, kernel = processes[language], kernels[language]
                proc["latency_ns"] = summary(proc["ns"])
                proc["peak_rss_kib"] = max(proc["rss_kib"])
                kernel["ns_per_operation"] = summary(
                    [ns / (len(batch_data) * repeats) for ns in kernel["batch_ns"]]
                )
                kernel["peak_rss_kib"] = max(kernel["rss_kib"])
            result[f"{name}/{mix}"] = dict(process=processes, kernel=kernels, batch_rows=len(batch_data),
                                          batch_repeats=repeats,
                                          process_successes=sum(evaluate(source, *a)[1] == 0 for a in process_data),
                                          batch_successes=sum(1 for answer in wanted if answer >> 32 == 0))
            print(f"H5_TIMING: {name}/{mix} checked {len(process_data)} process samples and "
                  f"{KERNEL_BLOCKS * KERNEL_SAMPLES} batches per implementation", flush=True)
    return result
