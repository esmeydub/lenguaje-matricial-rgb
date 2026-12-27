"""Build and validate the experimental optimizer, with optional matched timings."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from h4e.elf import BASE, Invalid, MAX_ELF, bounded, instructions, parse
from h4e.wire import read
from h5.corpus import differential_vectors, generated, generated_vectors
from h5.differential import differential, malformed
from h5.measure import summary
from h5.run import system_info
from h5.tools import HERE, bootstrap, call, control_elf, make_starts, meter, protect, stripped_size

from .audit import audit_pair
from .cases import fixtures
from .compare import order, run, runners


def compiler(work, clock):
    cmd = ["env", "RUSTFLAGS=-Dunsafe-code", f"CARGO_TARGET_DIR={work / 'target'}",
           "cargo", "build", "--offline", "--locked", "--release", "--quiet", "--manifest-path",
           work / "backends/cpu/Cargo.toml", "--example", "b016h5_loop"]
    meter(clock, cmd, timeout=90)
    return work / "target/release/examples/b016h5_loop"


def checked(path, standard, optimized, work, expected):
    baseline, candidate = (work / "plain.elf", work / "candidate.elf")
    for executable, elf in ((standard, baseline), (optimized, candidate)):
        elf.unlink(missing_ok=True)
        call([executable, "compile", path, elf])
    source = read(path)
    before, after = [parse(bounded(elf, MAX_ELF)) for elf in (baseline, candidate)]
    observed = audit_pair(before, after, source)
    assert observed == expected, (path, observed, expected)
    if not expected:
        assert baseline.read_bytes() == candidate.read_bytes(), path
    for elf in (baseline, candidate):
        elf.chmod(0o700)
    return {"baseline": baseline, "optimized": candidate}


def negative_audit(source, baseline, candidate):
    before, after = [parse(bounded(elf, MAX_ELF)) for elf in (baseline, candidate)]
    rows = instructions(after)
    first_check = next(row for row in rows if row.args == "$3,(%r11)" and row.op == "cmpl")
    bulk = next(row for row in rows if row.args == "$16381,(%r11)" and row.op == "subl")
    jump = next(row for row in rows if row.pc == first_check.end)
    mutations = ((first_check.end - 1, 2), (bulk.end - 4, 252), (jump.pc, 0x73))
    for pc, byte in mutations:
        bad = bytearray(candidate.read_bytes())
        assert bad[pc - BASE] != byte
        bad[pc - BASE] = byte
        try:
            audit_pair(before, parse(bad), source)
        except Invalid:
            continue
        raise AssertionError(f"accepted mutated optimization at {pc:x}")
    return len(mutations)


def benchmark(work, clock, standard, optimized, sources):
    path = sources / "entry-7.mrg"
    source = read(path)
    images = {}
    for name in ("add", "dispatch", "entry-3"):
        elf = work / f"{name}.elf"
        original = sources / f"{name}.mrg"
        call([standard, "compile", original, elf])
        images[name] = protect(elf, original)
    make_starts(work)
    tools = {"baseline": standard, "optimized": optimized, "c": None, "rust": None}
    keys = tuple(tools)
    outputs = {key: work / f"{key}.elf" for key in keys}
    measurements = {key: {"samples_ns": [], "rss_kib": []} for key in keys}
    for i in range(12):
        for key in order(keys, i):
            out = outputs[key]
            out.unlink(missing_ok=True)
            if tools[key] is None:
                ns, rss = control_elf(clock, work, key, "loop", out)
            else:
                ns, rss = meter(clock, [tools[key], "compile", path, out])
            measurements[key]["samples_ns"].append(ns)
            measurements[key]["rss_kib"].append(rss)
    before, after = [parse(bounded(outputs[key], MAX_ELF)) for key in ("baseline", "optimized")]
    assert audit_pair(before, after, source) == 1
    for key, file in outputs.items():
        file.chmod(0o700)
        record = measurements[key]
        record.update(latency_ns=summary(record["samples_ns"]), bytes=file.stat().st_size,
                      stripped_bytes=stripped_size(file, work), sha256=sha256(file.read_bytes()).hexdigest())
    matching = differential(path, outputs, differential_vectors("entry-7"))
    malformed_count = malformed(outputs)
    print(f"H5_LOOP_MATCHED: PASS vectors={matching['vectors']} runs={matching['executions']}", flush=True)
    paths = runners(work, clock, images, after)
    timing = run(work, clock, source, outputs, paths)
    return dict(compilation=measurements, timing=timing, matched=matching, malformed_io=malformed_count)


def experiment(work, record):
    cpu = int(os.environ.get("MRG_H5_CPU", min(os.sched_getaffinity(0))))
    os.sched_setaffinity(0, {cpu})
    clock = work / "meter"
    call(["gcc", "-std=c11", "-O3", "-Wall", "-Wextra", "-Werror", HERE / "meter.c", "-o", clock])
    stable, _ = bootstrap(work, clock)
    optimized = compiler(work, clock)
    sources = work / "sources"
    sources.mkdir()
    call([stable, "fixtures", sources])
    stable_sources = sorted(sources.glob("*.mrg"))
    # The shared stable C2 module contains the optimized function even when another public entry is selected.
    all_cases = [(p, int(p.stem.startswith("entry-")), differential_vectors(p.stem)) for p in stable_sources]
    all_cases.extend(fixtures(sources))
    for name, length, rounds, pivot in generated(sources):
        all_cases.append((sources / name, 0, generated_vectors(Path(name).stem, length, rounds, pivot)))
    results = {}
    for path, expected, vectors in all_cases:
        outputs = checked(path, stable, optimized, work, expected)
        if path.stem == "entry-7":
            rejected = negative_audit(read(path), outputs["baseline"], outputs["optimized"])
        results[path.stem] = {**differential(path, outputs, vectors), "rewrites": expected}
    vectors = sum(case["vectors"] for case in results.values())
    print(f"H5_LOOP_DIFFERENTIAL: PASS programs={len(results)} vectors={vectors} rejected_elf={rejected}",
          flush=True)
    report = dict(system=system_info(cpu), differential=results, rejected_elf=rejected)
    if record:
        report["benchmark"] = benchmark(work, clock, stable, optimized, sources)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", type=Path, help="capture a fresh benchmark report")
    args = parser.parse_args()
    if args.record and args.record.exists():
        parser.error("evidence destination must be new")
    with TemporaryDirectory(prefix="mrg-h5-loop-") as directory:
        report = experiment(Path(directory), bool(args.record))
    if args.record:
        with args.record.open("x", encoding="utf-8") as file:
            json.dump(report, file, indent=2, sort_keys=True)
            file.write("\n")
        print(f"H5_LOOP_BENCHMARK: PASS {args.record}")


if __name__ == "__main__":
    main()
