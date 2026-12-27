"""Integrate the two assigned component deliveries and validate the quote."""
import argparse
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
from random import Random

from workspace import Delivery, Workspace, draft
from authoring import Task, load_task, read
from link import path
from m02.model import MAX_U24, Permission, Right, ensure

ROOT = Path(__file__).resolve().parents[2]
EXAMPLE = ROOT / "examples/mrg_component_collaboration"
RATE, TOTAL, FEE = map(path, ("tarifas/cotizar", "pedidos/total", "tarifas/recargo"))
PLAIN = path("pedidos/sin_recargo")
HOST = "integrador"
POLICY = (("ia_tarifas", Task("tarifas/cotizar", ("base",), ("u24",), ("u24",), 6, (), ("recargo",), True)),
          ("ia_pedidos", Task("pedidos/total", ("primero", "segundo"), ("u24", "u24"), ("u24",),
                              20, ("importe",), (), True)))
GRANTS = frozenset((Permission(Right.INVOKE, TOTAL), Permission(Right.INVOKE, RATE),
                    Permission(Right.READ, FEE)))
PLAIN_GRANTS = frozenset((Permission(Right.INVOKE, PLAIN),))


def fixtures():
    rng = Random(140019)
    left = (0, 1, 42, MAX_U24 - 30, MAX_U24 - 14, MAX_U24 - 7, MAX_U24)
    return [(a, b) for a in left for b in left] + [(rng.randrange(MAX_U24), rng.randrange(MAX_U24))
                                                  for _ in range(79)]


def behavior(release):
    fee = (14 if release.snapshot.token(RATE).generation else 7)
    charge = (11 if release.snapshot.token(TOTAL).generation else 0)
    for a, b in fixtures():
        expected = a + b + 2 * fee + charge
        got = release.run(TOTAL, (a, b), GRANTS, 20)
        wanted = (None, "overflow") if expected > MAX_U24 else ((expected,), None)
        ensure((got.values, got.error) == wanted, "integration_behavior", TOTAL)
        if not got.error:
            ensure(got.reads == (FEE, FEE), "resource_trace", TOTAL)
    rate = release.run(RATE, (100,), GRANTS, 6)
    plain = release.run(PLAIN, (100, 200), PLAIN_GRANTS, 1)
    ensure((rate.values, rate.reads) == ((100 + fee,), (FEE,)), "integration_behavior", RATE)
    ensure((plain.values, plain.reads) == ((300,), ()), "integration_behavior", PLAIN)
    return len(fixtures()) + 2


def prepare():
    workspace = Workspace(read(EXAMPLE / "base.json"), POLICY, (HOST,), behavior)
    release = workspace.read()
    deliveries = []
    for actor, expected in POLICY:
        folder = EXAMPLE / actor.removeprefix("ia_")
        ensure(load_task(folder / "task.json") == expected, "task_policy")
        raw = (folder / "proposal.json").read_text(encoding="utf-8")
        deliveries.append(Delivery(actor, draft(release, path(expected.entry), raw)))
    return workspace, tuple(deliveries)


def integrate():
    workspace, deliveries = prepare()
    previous = workspace.read()
    published = workspace.publish(HOST, deliveries)
    report = dict(base_version=previous.snapshot.version, version=published.snapshot.version,
                  publisher=published.publisher, changes=[asdict(change) for change in published.changes],
                  catalog_sha256=sha256(published.catalog_bytes).hexdigest(), functional_cases=behavior(published),
                  base_total=previous.run(TOTAL, (100, 200), GRANTS, 20).values[0],
                  merged_total=published.run(TOTAL, (100, 200), GRANTS, 20).values[0])
    return published, report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog", type=Path)
    parser.add_argument("--record", type=Path)
    args = parser.parse_args()
    if args.catalog and args.record and args.catalog.resolve() == args.record.resolve():
        parser.error("catalog and record must be distinct files")
    if any(p and p.exists() for p in (args.catalog, args.record)):
        parser.error("destination must be new")
    release, report = integrate()
    if args.catalog:
        with args.catalog.open("xb") as stream:
            stream.write(release.catalog_bytes)
    if args.record:
        with args.record.open("x", encoding="utf-8") as stream:
            json.dump(report, stream, sort_keys=True, indent=2)
            stream.write("\n")
    print(json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    main()
