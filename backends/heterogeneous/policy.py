"""Cost policy calibrated from the verified Phase 10 measurements."""
from dataclasses import dataclass
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GPU_CLASSES = ("discrete", "integrated")
PREFIX = {"vector": "VECTOR", "reduction": "REDUCTION", "matmul": "MATMUL"}
CALIBRATED_CPU = "AMD Ryzen 9 PRO 7940HS"
MAX_VECTOR = 4194304
MAX_DIMENSION = 1024
DEFAULT_MEMORY = 256 * 1024 * 1024
PROBE_RESERVE_NS = 160_000_000


@dataclass(frozen=True)
class Work:
    kind: str
    shape: tuple[int, ...]

    def __post_init__(self):
        if self.kind not in PREFIX:
            raise ValueError("unknown MRG operation")
        if self.kind == "matmul":
            if len(self.shape) != 3 or any(not 1 <= x <= MAX_DIMENSION for x in self.shape):
                raise ValueError("matrix dimensions must be between 1 and 1024")
        elif len(self.shape) != 1 or not 0 <= self.shape[0] <= MAX_VECTOR:
            raise ValueError("vector length outside the profile")

    @property
    def inputs(self):
        if self.kind == "matmul":
            m, k, n = self.shape
            return 4 * m * k, 4 * k * n
        count, = self.shape
        return (4 * count, 4 * count) if self.kind == "vector" else (4 * count,)

    @property
    def output(self):
        if self.kind == "matmul":
            m, _, n = self.shape
            return 4 * m * n
        return 8 * self.shape[0] if self.kind == "vector" else 12

    @property
    def operations(self):
        if self.kind == "matmul":
            m, k, n = self.shape
            return m * k * n
        return self.shape[0]

    @property
    def traffic(self):
        return sum(self.inputs) + self.output


def measured(kind, target):
    path = ROOT / "evidence" / f"GPU_{PREFIX[kind]}_{target.upper()}.json"
    report = json.loads(path.read_text())
    rows = {}
    for label, record in report["measurements"].items():
        shape = tuple(record["shape"]) if kind == "matmul" else (int(label),)
        rows[Work(kind, shape)] = record
    return report, rows


def blend(points, x):
    # Clamp small cases to the first measurement. Every profile caps large inputs.
    ordered = sorted(points)
    x0, y0 = ordered[0]
    for x1, y1 in ordered[1:]:
        if x <= x0:
            return y0
        if x <= x1:
            return round(y0 + (y1 - y0) * (x - x0) / (x1 - x0))
        x0, y0 = x1, y1
    return y0


def predict(work, repeats, target):
    report, rows = measured(work.kind, target)
    exact = rows.get(work)
    # Rectangular measurements are used at their exact shape. Between nodes,
    # square measurements provide a monotone coordinate for arithmetic.
    basis = {w: r for w, r in rows.items() if w.kind != "matmul" or len(set(w.shape)) == 1}

    def median_metric(name, key):
        if exact:
            return exact["timing"][name]["p50"]
        return blend([(key(w), r["timing"][name]["p50"]) for w, r in basis.items()], key(work))

    cpu = median_metric("cpu_ns", lambda w: w.operations)
    compute = median_metric("kernel_ns", lambda w: w.operations)
    upload = median_metric("upload_ns", lambda w: sum(w.inputs))
    download = median_metric("download_ns", lambda w: w.output)
    if exact:
        steady = exact["timing"]["vulkan_total_ns"]["p50"]
    else:
        residual = blend([
            (w.traffic, max(0, r["timing"]["vulkan_total_ns"]["p50"] -
                            sum(r["timing"][name]["p50"] for name in ("upload_ns", "kernel_ns", "download_ns"))))
            for w, r in basis.items()
        ], work.traffic)
        steady = upload + compute + download + residual
    setup = exact["setup_ns"] if exact else blend([(w.traffic, r["setup_ns"]) for w, r in basis.items()],
                                                   work.traffic)
    compilation = report.get("compilation", report.get("build"))
    shader = compilation.get("spirv_ns", compilation.get("spirv_compile_ns"))
    harness = compilation.get("harness_ns", compilation.get("native_harness_build_ns"))
    startup = PROBE_RESERVE_NS + shader + harness + report["device"]["initialization_ns"] + setup
    device_bytes = 2 * work.traffic
    if work.kind == "reduction":
        device_bytes += min((work.shape[0] + 255) // 256, 2048) * 16
    # Allocation alignment and small driver requirements are budgeted separately.
    device_bytes += 16384
    return dict(kind=target, fingerprint=[report["device"]["name"], report["device"]["driver_version"]],
                source="measured" if exact else "interpolated", cpu_per_request_ns=cpu,
                upload_ns=upload, kernel_ns=compute, download_ns=download, gpu_per_request_ns=steady,
                startup_ns=startup, probe_reserve_ns=PROBE_RESERVE_NS, gpu_batch_ns=startup + repeats * steady, device_budget_bytes=device_bytes)


def choose(work, repeats, cpumodel, budget, probe):
    estimates = [predict(work, repeats, target) for target in GPU_CLASSES]
    cpu = min(x["cpu_per_request_ns"] for x in estimates) * repeats
    decision = dict(backend="cpu", reason="cold_or_transfer_cost", cpu_batch_ns=cpu,
                    estimates=estimates, upload_bytes=sum(work.inputs), download_bytes=work.output,
                    shape=work.shape, repetitions=repeats, budget_bytes=budget)
    if work.operations == 0:
        decision["reason"] = "empty_input"
        return decision
    if CALIBRATED_CPU not in cpumodel:
        decision["reason"] = "uncalibrated_cpu"
        return decision
    useful = [x for x in estimates if x["gpu_batch_ns"] * 5 <= cpu * 4]
    if not useful:
        return decision
    allowed = [x for x in useful if x["device_budget_bytes"] <= budget]
    if not allowed:
        decision["reason"] = "memory_budget"
        return decision
    devices = probe()
    available = [x for x in allowed if devices.get(x["kind"]) == x["fingerprint"]]
    if not available:
        decision["reason"] = "no_calibrated_gpu"
        return decision
    winner = min(available, key=lambda x: x["gpu_batch_ns"])
    decision.update(backend=winner["kind"], reason="estimated_advantage")
    return decision
