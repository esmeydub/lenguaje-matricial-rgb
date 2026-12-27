"""Build, validate and measure the independent H5 controls and H4-E output."""
import argparse
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
from tempfile import TemporaryDirectory

from h4e.wire import read

from .corpus import MATCHED, SEED, differential_vectors, generated, generated_vectors
from .differential import differential, malformed
from .measure import COMPILE_SAMPLES, LANGUAGES, order, runtime, summary
from .tools import (
    CFLAGS, HERE, ROOT, RUSTFLAGS, bootstrap, call, control_elf, kernel_runners,
    make_starts, meter, protect, stripped_size,
)


def version(*command):
    return subprocess.check_output(command, text=True).splitlines()[0]


def system_info(cpu):
    model = next((line.split(":", 1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
                  if line.startswith("model name")), "unknown")
    return dict(cpu=model, pinned_cpu=cpu, system=platform.platform(),
                gcc=version("gcc", "--version"), rustc=version("rustc", "--version"),
                linker=version("ld", "--version"), python=platform.python_version(),
                c_options=CFLAGS, rust_options=RUSTFLAGS, seed=SEED)


def make_matched(work, clock, compiler, sources, repeats):
    paths, evidence = {}, {}
    make_starts(work)
    for kernel, source_name in MATCHED.items():
        source = sources[source_name]
        paths[kernel] = {language: work / f"{kernel}-{language}.elf" for language in LANGUAGES}
        logs = {language: dict(ns=[], rss_kib=[]) for language in LANGUAGES}
        inspect_mrg = {"ns": [], "rss_kib": []}
        for i in range(repeats):
            for language in order(i):
                out = paths[kernel][language]
                out.unlink(missing_ok=True)
                if language == "mrg":
                    ns, rss = meter(clock, [compiler, "compile", source, out])
                    audit_ns, audit_rss = meter(clock, [sys.executable, "-B", "-m", "h4e.verify", source, out])
                    inspect_mrg["ns"].append(audit_ns)
                    inspect_mrg["rss_kib"].append(audit_rss)
                else:
                    ns, rss = control_elf(clock, work, language, kernel, out)
                logs[language]["ns"].append(ns)
                logs[language]["rss_kib"].append(rss)
        for language in LANGUAGES:
            record = logs[language]
            record["latency_ns"] = summary(record["ns"])
            record["peak_rss_kib"] = max(record["rss_kib"])
            out = paths[kernel][language]
            record["bytes"] = out.stat().st_size
            record["stripped_bytes"] = stripped_size(out, work)
        inspect_mrg["latency_ns"] = summary(inspect_mrg["ns"])
        inspect_mrg["peak_rss_kib"] = max(inspect_mrg["rss_kib"])
        evidence[kernel] = dict(build=logs, mrg_structural_audit=inspect_mrg)
    return paths, evidence


def experiment(work, measure):
    chosen = int(os.environ.get("MRG_H5_CPU", min(os.sched_getaffinity(0))))
    os.sched_setaffinity(0, {chosen})
    report = dict(system=system_info(chosen))
    clock = work / "meter"
    call(["gcc", "-std=c11", "-O3", "-Wall", "-Wextra", "-Werror", HERE / "meter.c", "-o", clock])
    compiler, bootstrap_sample = bootstrap(work, clock)
    report["compiler_bootstrap"] = dict(ns=bootstrap_sample[0], peak_rss_kib=bootstrap_sample[1])

    sources_dir = work / "sources"
    sources_dir.mkdir()
    call([compiler, "fixtures", sources_dir])
    extra = {Path(name).stem: (length, rounds, pivot)
             for name, length, rounds, pivot in generated(sources_dir)}
    sources = {path.stem: path for path in sources_dir.glob("*.mrg")}
    report["source_bytes"] = dict(
        mrg={name: sources[name].stat().st_size for name in MATCHED.values()},
        c=(HERE / "control.c").stat().st_size, rust=(HERE / "control.rs").stat().st_size,
    )
    paths, report["compilation"] = make_matched(
        work, clock, compiler, sources, COMPILE_SAMPLES if measure else 1,
    )

    indexed = {source_name: kernel for kernel, source_name in MATCHED.items()}
    images, results = {}, {}
    for name, source in sorted(sources.items()):
        if name in indexed:
            programs = paths[indexed[name]]
        else:
            executable = work / f"{name}.elf"
            call([compiler, "compile", source, executable])
            programs = {"mrg": executable}
        image = protect(programs["mrg"], source)
        if name in indexed:
            images[name] = image
        inputs = generated_vectors(name, *extra[name]) if name in extra else differential_vectors(name)
        results[name] = differential(source, programs, inputs)
        print(f"H5_DIFFERENTIAL: {name} executions={results[name]['executions']}", flush=True)
    report["differential"] = results
    report["malformed_io"] = sum(malformed(programs) for programs in paths.values())
    report["total_vectors"] = sum(record["vectors"] for record in results.values())
    report["total_executions"] = sum(record["executions"] for record in results.values())
    print(f"H5_DIFFERENTIAL: PASS programs={len(results)} vectors={report['total_vectors']} "
          f"native_executions={report['total_executions']} malformed_io={report['malformed_io']}", flush=True)

    if measure:
        runners = kernel_runners(work, clock, images)
        report["runtime"] = runtime(work, clock, paths, runners, sources)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", type=Path, help="measure and create a new JSON evidence file")
    args = parser.parse_args()
    if args.record and args.record.exists():
        parser.error("evidence destination must be new")
    with TemporaryDirectory(prefix="mrg-h5-") as directory:
        report = experiment(Path(directory), bool(args.record))
    if args.record:
        with args.record.open("x", encoding="utf-8") as stream:
            json.dump(report, stream, indent=2, sort_keys=True)
            stream.write("\n")
        print(f"H5_MEASUREMENT: PASS {args.record}")


if __name__ == "__main__":
    main()
