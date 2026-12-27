"""Deterministic workloads and the three-profile comparison."""
import csv
from statistics import median
import sys
from time import perf_counter_ns

from .codec import LINEAR, decode, encode
from .model import CODE, DATA, Region


def corpus(count, sparse):
    stride_x, stride_y = (16, 4) if sparse else (4, 1)
    regions = []
    for i in range(count):
        x, y = (i % 16) * stride_x, (i // 16) * stride_y
        code_id = i * 2 + 1
        pixels = bytes((1, i % 256, 0, 1, (i + 1) % 256, 0, 2, 2, 1))
        regions.append(Region(code_id, CODE, x, y, code_id + 1, code_id - 2 if i else 0, pixels))
        regions.append(Region(code_id + 1, DATA, x + 3, y, 0, 0, (i + 5).to_bytes(3, "big")))
    return (min(16, count) * stride_x, ((count + 15) // 16) * stride_y), regions


def benchmark(samples):
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow(("pairs", "layout", "profile", "total_bytes", "padding_bytes", "median_ns", "p95_ns"))
    labels = ("linear", "explicit", "geometric")
    for n in (1, 16, 128):
        for sparse in (False, True):
            dimensions, regions = corpus(n, sparse)
            payload = [encode(profile, dimensions, regions) for profile in range(3)]
            expected = decode(payload[LINEAR])
            assert len(expected) == n
            for encoded in payload:
                assert decode(encoded) == expected
            times = [[], [], []]
            for rep in range(samples):
                # Rotate the measurement order to reduce fixed order effects.
                for index in range(3):
                    profile = (rep + index) % 3
                    start = perf_counter_ns()
                    decoded = decode(payload[profile])
                    times[profile].append(perf_counter_ns() - start)
                    assert decoded == expected
            for profile, (encoded, timings) in enumerate(zip(payload, times)):
                padding = (dimensions[0] * dimensions[1] - 4 * n) * 3 if profile else 0
                p95 = sorted(timings)[(95 * len(timings) + 99) // 100 - 1]
                out.writerow((n, "sparse" if sparse else "dense", labels[profile],
                              len(encoded), padding, int(median(timings)), p95))
