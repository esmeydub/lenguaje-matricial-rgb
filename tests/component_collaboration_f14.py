"""Exercise authority, dependency tokens, concurrent publication and batch rollback."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import sys
from threading import Barrier

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "engine/component_collaboration"))

from demo import EXAMPLE, FEE, GRANTS, HOST, PLAIN, POLICY, RATE, TOTAL, behavior, integrate, prepare
from workspace import Delivery, Workspace, draft
from link import read
from m02.model import Permission, Rejected, Right


def reject(workspace, code, operation):
    head = workspace.read()
    try:
        operation()
    except Rejected as error:
        assert error.code == code, (error, code)
        assert workspace.read() is head
    else:
        raise AssertionError(f"expected {code}")


def authority():
    workspace, (rates, orders) = prepare()
    base = workspace.read()
    reject(workspace, "publish_authority", lambda: workspace.publish(rates.actor, (rates, orders)))
    reject(workspace, "edit_authority", lambda: workspace.publish(HOST, (replace(rates, actor=orders.actor),)))
    reject(workspace, "edit_authority", lambda: workspace.publish(HOST, (replace(orders, actor="otro"),)))
    forged = json.loads(rates.proposal.raw)
    forged["actor"] = rates.actor
    forged["scope"] = ["tarifas/cotizar", "pedidos/total"]
    escalated = replace(rates, proposal=replace(rates.proposal, raw=json.dumps(forged)))
    reject(workspace, "proposal_fields", lambda: workspace.publish(HOST, (escalated,)))
    reject(workspace, "stale_region", lambda: workspace.publish(HOST, (
        replace(orders, proposal=replace(orders.proposal, target=replace(orders.proposal.target, generation=2))),
    )))
    reject(workspace, "stale_dependencies", lambda: workspace.publish(HOST, (
        replace(orders, proposal=replace(orders.proposal, references=())),
    )))
    stale = tuple(replace(ref, generation=1) if ref.id == RATE else ref for ref in orders.proposal.references)
    reject(workspace, "stale_dependencies", lambda: workspace.publish(HOST, (
        replace(orders, proposal=replace(orders.proposal, references=stale)),
    )))
    reject(workspace, "merge_conflict", lambda: workspace.publish(HOST, (rates, rates)))
    assert base.run(TOTAL, (100, 200), GRANTS, 20).values == (314,)
    reject(workspace, "entry_authority", lambda: base.run(TOTAL, (100, 200),
           GRANTS - {Permission(Right.READ, FEE)}, 20))


def merge():
    workspace, (rates, orders) = prepare()
    base = workspace.read()
    corrupted = json.loads(orders.proposal.raw)
    next(step for step in corrupted["steps"] if step["op"] == "literal")["value"] = 10
    bad = replace(orders, proposal=replace(orders.proposal, raw=json.dumps(corrupted)))
    reject(workspace, "integration_behavior", lambda: workspace.publish(HOST, (rates, bad)))
    forbidden = json.loads(rates.proposal.raw)
    forbidden["steps"][0]["target"] = "recurso_no_autorizado"
    bad = replace(rates, proposal=replace(rates.proposal, raw=json.dumps(forbidden)))
    reject(workspace, "read_not_allowed", lambda: workspace.publish(HOST, (orders, bad)))
    published = workspace.publish(HOST, (rates, orders))
    other, submissions = prepare()
    reverse = other.publish(HOST, tuple(reversed(submissions)))
    assert published.catalog_bytes == reverse.catalog_bytes and published.changes == reverse.changes
    assert published.snapshot.version == 1
    assert {k for k in published.snapshot.regions if published.snapshot.token(k).generation} == {RATE, TOTAL}
    assert published.snapshot.regions[PLAIN] == base.snapshot.regions[PLAIN]
    assert published.run(TOTAL, (100, 200), GRANTS, 20).values == (339,)
    assert base.run(TOTAL, (100, 200), GRANTS, 20).values == (314,)
    reject(workspace, "stale_version", lambda: workspace.publish(HOST, (rates, orders)))

    solo_rates, solo = prepare()
    first = solo_rates.publish(HOST, (solo[0],))
    assert first.run(TOTAL, (100, 200), GRANTS, 20).values == (328,)
    reject(solo_rates, "stale_version", lambda: solo_rates.publish(HOST, (solo[1],)))
    rebased = Delivery(solo[1].actor, draft(first, TOTAL, solo[1].proposal.raw))
    after = solo_rates.publish(HOST, (rebased,))
    assert after.snapshot.version == 2 and after.catalog_bytes == published.catalog_bytes

    solo_orders, solo = prepare()
    assert solo_orders.publish(HOST, (solo[1],)).run(TOTAL, (100, 200), GRANTS, 20).values == (325,)


def joint_budget():
    base = read(EXAMPLE / "base.json")
    base["modules"][1]["components"][0]["budget"] = 10
    restricted = (POLICY[0], (POLICY[1][0], replace(POLICY[1][1], budget=10)))
    raw = tuple((EXAMPLE / actor.removeprefix("ia_") / "proposal.json").read_text() for actor, _ in restricted)

    def fixture():
        workspace = Workspace(base, restricted, (HOST,), lambda _: None)
        release = workspace.read()
        return workspace, tuple(Delivery(actor, draft(release, key, body))
                                for (actor, _), key, body in zip(restricted, (RATE, TOTAL), raw, strict=True))

    for i in (0, 1):
        w, pair = fixture()
        solo = w.publish(HOST, (pair[i],))
        assert solo.snapshot.summaries[TOTAL].cost == 9
    w, pair = fixture()
    reject(w, "region_budget", lambda: w.publish(HOST, pair))
    assert w.read().snapshot.summaries[TOTAL].cost == 7


def concurrent():
    workspace, pair = prepare()
    start = Barrier(2)

    def publish(submission):
        start.wait()
        try:
            return workspace.publish(HOST, (submission,)).snapshot.version
        except Rejected as error:
            return error.code

    with ThreadPoolExecutor(2) as pool:
        outcomes = set(pool.map(publish, pair))
    assert outcomes == {1, "stale_version"}
    assert behavior(workspace.read()) == 130


if __name__ == "__main__":
    authority()
    merge()
    joint_budget()
    concurrent()
    release, report = integrate()
    assert sha256(release.catalog_bytes).hexdigest() == report["catalog_sha256"]
    print("MRG_F14: PASS actors=2 merged_regions=2 functional_cases=130 concurrent_publishers=2")
