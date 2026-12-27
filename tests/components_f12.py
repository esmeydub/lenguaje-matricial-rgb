"""Phase 12 module composition, publication and reference-density experiment."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "engine/components"), str(ROOT / "benchmarks")]

from link import link, path, read
from m02.model import Permission, Rejected, Right
from system import System

SOURCE = ROOT / "examples/mrg_components/cotizador.json"
ENTRY = path("pedidos/total")
PRIVATE = path("tarifas/cotizar/aplicar")
FEE = path("tarifas/cotizar/recargo")
GRANTS = frozenset((Permission(Right.INVOKE, ENTRY), Permission(Right.INVOKE, path("tarifas/cotizar")),
                    Permission(Right.INVOKE, PRIVATE), Permission(Right.READ, FEE)))


def reject(reason, operation):
    try:
        operation()
    except Rejected as error:
        assert error.code == reason, (reason, error)
    else:
        raise AssertionError(f"expected {reason}")


def make(doc):
    return System(link(doc))


def damaged(doc, change):
    item = deepcopy(doc)
    change(item)
    return make(item)


def contracts(doc):
    system = make(doc)
    initial = system.read()
    assert initial.summaries[ENTRY].depth == 3
    assert initial.summaries[ENTRY].cost == 9
    outcome = system.run(ENTRY, (100, 200), GRANTS, 9)
    assert (outcome.values, outcome.reads, outcome.remaining) == ((314,), (FEE, FEE), 0)
    assert system.run(ENTRY, (100, 200), GRANTS, 8).error == "fuel"
    assert system.run(ENTRY, (0xffffff, 0), GRANTS, 9).error == "overflow"
    reject("private_entry", lambda: system.run(PRIVATE, (1,), GRANTS, 9))
    reject("entry_authority", lambda: system.run(ENTRY, (100, 200),
                                                GRANTS - {Permission(Right.READ, FEE)}, 9))
    reject("private_import", lambda: damaged(doc, lambda d: d["modules"][1]["imports"].update(
        importe="tarifas/cotizar/aplicar")))
    reject("missing_import", lambda: damaged(doc, lambda d: d["modules"][1]["imports"].clear()))
    reject("unused_import", lambda: damaged(doc, lambda d: d["modules"][1]["imports"].update(
        otro="tarifas/cotizar")))
    reject("duplicate_module", lambda: damaged(doc, lambda d: d["modules"].append(d["modules"][0])))
    reject("cycle", lambda: damaged(doc, lambda d: d["modules"][0]["components"][1]["body"].append(
        ["call", "cotizar", [[None, 0]]])))
    reject("signature", lambda: damaged(doc, lambda d: d["modules"][0]["components"][0].update(
        inputs=["u24"] * 16, result=[])))
    assert system.read() is initial

    token = initial.token(FEE)
    grant = frozenset((FEE,))
    reject("edit_authority", lambda: system.update_resource(initial, token, 9, frozenset()))
    reject("data_type", lambda: system.update_resource(initial, token, True, grant))
    assert system.read() is initial
    update = system.update_resource(initial, token, 9, grant)
    assert update.checked == frozenset((FEE, PRIVATE, ENTRY, path("tarifas/cotizar")))
    assert update.snapshot.version == 1 and update.snapshot.token(FEE).generation == 1
    assert initial.run(ENTRY, (100, 200), GRANTS, 9).values == (314,)
    assert system.run(ENTRY, (100, 200), GRANTS, 9).values == (318,)
    unrelated = path("pedidos/sin_recargo")
    assert update.snapshot.regions[unrelated] is initial.regions[unrelated]
    reject("stale_version", lambda: system.update_resource(initial, token, 10, grant))
    reject("stale_reference", lambda: system.update_resource(update.snapshot, token, 10, grant))

    candidate = deepcopy(doc)
    rate = candidate["modules"][0]
    rate["resources"][0]["value"] = 9
    rate["components"][1]["body"].append(["add", [1, 0], [0, 0]])
    rate["components"][1]["result"] = [[2, 0]]
    v1 = system.read()
    component = v1.token(PRIVATE)
    reject("edit_authority", lambda: system.update_component(v1, component, make(candidate), grant))
    changes_other = deepcopy(candidate)
    changes_other["modules"][0]["resources"][0]["value"] = 15
    reject("component_scope_change", lambda: system.update_component(v1, component, make(changes_other),
                                                                    frozenset((PRIVATE,))))
    update = system.update_component(v1, component, make(candidate), frozenset((PRIVATE,)))
    assert update.snapshot.version == 2 and update.snapshot.token(PRIVATE).generation == 1
    assert system.run(ENTRY, (100, 200), GRANTS, 11).values == (336,)
    assert v1.run(ENTRY, (100, 200), GRANTS, 9).values == (318,)

    racing = Barrier(2)
    base = system.read()

    def compete(value):
        racing.wait()
        try:
            return system.update_resource(base, base.token(FEE), value, grant).snapshot.version
        except Rejected as error:
            return error.code

    with ThreadPoolExecutor(2) as pool:
        result = list(pool.map(compete, [10, 11]))
    assert set(result) == {3, "stale_version"}
    return dict(resource_checked=4, component_checked=len(update.checked), competing_writers=2)


def benchmark(doc):
    system = make(doc)
    instances = [[i, 2 * i] for i in range(100)]
    results = [system.run(ENTRY, tuple(values), GRANTS, 9).values[0] for values in instances]
    assert results == [3 * i + 14 for i in range(100)]
    registration = dict(entry="/".join(ENTRY), fuel=9,
                        grants=sorted(f"{p.right.value}:{'/'.join(p.region)}" for p in GRANTS))

    def payload(*data):
        return json.dumps(data, sort_keys=True, separators=(",", ":")).encode()

    shared = payload([doc], [[0, registration, args] for args in instances])
    duplicated = payload([[doc, registration, args] for args in instances])
    assert len(shared) < len(duplicated)
    return dict(instances=100, definitions=6, shared_bytes=len(shared), duplicated_bytes=len(duplicated),
                outputs_sha256=sha256(payload(results)).hexdigest())


if __name__ == "__main__":
    doc = read(SOURCE)
    print(json.dumps(dict(contracts=contracts(doc), reuse=benchmark(doc)), sort_keys=True))
    print("MRG_F12: PASS")
