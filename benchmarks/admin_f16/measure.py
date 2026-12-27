"""Measure administrative operations using SQLite and the actual MRG package."""
import argparse
import json
import math
from pathlib import Path
import platform
import sqlite3
from statistics import median
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "engine/admin_f16"))
from package import load
from service import Admin
from store import COMPLETED, PENDING, Store

SOURCE = ROOT / "examples/mrg_admin/sistema.mrg"


def timed(series, function, *args):
    before = perf_counter_ns()
    value = function(*args)
    series.append(perf_counter_ns() - before)
    return value


def stats(samples):
    ordered = sorted(samples)
    return dict(p50=median(samples), p95=ordered[math.ceil(.95 * len(samples)) - 1],
                p99=ordered[math.ceil(.99 * len(samples)) - 1], samples=samples)


def measure():
    sessions = {key: [] for key in ("create", "transition", "list_filtered", "summary")}
    expected = [0, 0, 0, 0]
    sum_completed = 0
    with TemporaryDirectory(prefix="mrg-admin-bench-") as folder:
        db = Path(folder) / "orders.sqlite"
        store = Store(db)
        admin = Admin(load(SOURCE), store)
        for i in range(1000):
            order = timed(sessions["create"], admin.create, f"Cliente {i:04}", str(i), str(2*i))
            assert order.total == 3*i + 39
            mode = i % 4
            if mode in (1, 2):
                order = timed(sessions["transition"], admin.change, order.id, order.generation, "advance")
                if mode == 2:
                    order = timed(sessions["transition"], admin.change, order.id, order.generation, "advance")
            elif mode == 3:
                order = timed(sessions["transition"], admin.change, order.id, order.generation, "cancel")
            assert order.status == mode
            expected[mode] += 1
            if mode == COMPLETED:
                sum_completed += order.total
        for _ in range(100):
            rows = timed(sessions["list_filtered"], store.list, PENDING, 50)
            assert len(rows) == 50 and all(x.status == PENDING for x in rows)
            assert timed(sessions["summary"], store.summary) == (tuple(expected), sum_completed)
        store.close()
        disk_bytes = db.stat().st_size
    return dict(package_bytes=SOURCE.stat().st_size, database_bytes=disk_bytes, orders=1000,
                platform=platform.platform(), sqlite=sqlite3.sqlite_version,
                python=platform.python_version(), final_counts=expected, completed_total=sum_completed,
                timing_ns={k: stats(v) for k, v in sessions.items()})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", type=Path)
    args = parser.parse_args()
    report = measure()
    if args.record:
        with args.record.open("x", encoding="utf-8") as stream:
            json.dump(report, stream, sort_keys=True, indent=2)
            stream.write("\n")
    print({key: value["p50"] for key, value in report["timing_ns"].items()})


if __name__ == "__main__":
    main()
