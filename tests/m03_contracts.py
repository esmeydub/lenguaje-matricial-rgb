"""M03 validation equivalence, stale references, and publication tests."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
from random import Random
import sys
from threading import Barrier

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "benchmarks"))

from m02.experiment import APP, BIAS, GRANTS, READ_BIAS, SEED, STEP, fixture
from m02.model import Call, Definition, Literal, Read, Rejected, Type
from m03.experiment import SHARED, UNUSED, benchmark, empty_contract, literal_edit, make_patch, workload
from m03.snapshot import Token, initial_snapshot
from m03.store import Store
from m03.transform import validate_full, validate_incremental


def case_contracts():
    app, sub, seed, bias = fixture()
    app = replace(app, contract=replace(app.contract, budget=10))
    store = Store((app, sub, seed, bias))
    start = store.read()
    assert start.dependents[BIAS] == {STEP}
    assert start.dependents[SEED] == {APP}

    bias_edit = make_patch(start, replace(bias, value=3))
    full = validate_full(start, bias_edit, frozenset((BIAS,)))
    commit = store.commit(bias_edit, frozenset((BIAS,)))
    first = store.read()
    assert commit.snapshot is first and first == full.snapshot
    assert first.version == 1 and first.token(BIAS) == Token(BIAS, 1)
    assert commit.checked == {BIAS, STEP, APP} and SEED not in commit.checked
    assert first.token(STEP) == start.token(STEP)
    assert first.regions[SEED] is start.regions[SEED]
    assert first.run(APP, (2, 12), GRANTS, 10).values == (15, False)
    assert start.run(APP, (2, 12), GRANTS, 10).values == (11, True)

    # Add a direct edge for an already delegated and declared read.
    linked = replace(app, steps=app.steps + (Read(BIAS),), contract=replace(
        app.contract, dependencies=app.contract.dependencies | {BIAS},
    ))
    link_edit = make_patch(first, linked)
    commit = store.commit(link_edit, frozenset((APP,)))
    second = commit.snapshot
    assert second == validate_full(first, link_edit, frozenset((APP,))).snapshot
    assert commit.checked == {APP}
    assert second.dependents[BIAS] == {APP, STEP}
    assert second.run(APP, (2, 12), GRANTS, 10).reads == (SEED, BIAS, BIAS, BIAS)
    unlink = make_patch(second, app)
    commit = store.commit(unlink, frozenset((APP,)))
    assert commit.snapshot == validate_full(second, unlink, frozenset((APP,))).snapshot
    assert commit.snapshot.dependents[BIAS] == {STEP}
    assert commit.snapshot.version == 3
    assert second.dependents[BIAS] == {APP, STEP}

    rejected = 0

    def reject(code, editor, patch, rights):
        nonlocal rejected
        head = editor.read()
        for action in (
            lambda: validate_incremental(head, patch, rights),
            lambda: validate_full(head, patch, rights),
            lambda: editor.commit(patch, rights),
        ):
            try:
                action()
            except Rejected as error:
                assert error.code == code, (code, error)
            else:
                raise AssertionError(f"se aceptó {code}")
            assert editor.read() is head
        rejected += 1

    current = store.read()
    app_right = frozenset((APP,))
    add_read = make_patch(current, linked)
    bias_right = frozenset((BIAS,))
    reject("edit_authority", store, add_read, bias_right)
    reject("edit_authority", store, add_read, APP)
    reject("stale_version", store, bias_edit, bias_right)
    reject("stale_reference", store, replace(add_read, target=start.token(APP)), app_right)
    reject("stale_reference", store, replace(add_read, references=(
        start.token(BIAS), current.token(SEED), current.token(STEP),
    )), app_right)
    reject("missing_reference", store, replace(add_read, references=(
        current.token(BIAS), current.token(SEED), Token(("missing",), 0),
    )), app_right)
    reject("reference_set", store, replace(add_read, references=add_read.references[:-1]), app_right)
    reject("reference_set", store, replace(add_read, references=(current.token(BIAS),) * 3), app_right)
    reject("identity_change", store, replace(add_read, replacement=replace(linked, id=("other",))), app_right)
    reject("identity_change", store, replace(add_read, replacement=replace(bias, id=APP)), app_right)
    reject("signature_change", store, make_patch(current, replace(bias, type=Type.BOOL, value=True)), bias_right)
    reject("signature_change", store, make_patch(current, replace(app, contract=replace(
        app.contract, inputs=(Type.BOOL, Type.U24)))), app_right)
    reject("signature_change", store, make_patch(current, replace(app, contract=replace(
        app.contract, outputs=(Type.BOOL, Type.BOOL)))), app_right)
    reject("permission_change", store, make_patch(current, replace(app, contract=replace(
        app.contract, permissions=app.contract.permissions - {READ_BIAS}))), app_right)
    reject("permission_change", store, make_patch(current, replace(sub, contract=replace(
        sub.contract, permissions=GRANTS))), frozenset((STEP,)))
    reject("effect_change", store, make_patch(current, replace(app, contract=replace(
        app.contract, reads=frozenset((BIAS,))))), app_right)
    reject("budget_change", store, make_patch(current, replace(app, contract=replace(
        app.contract, budget=11))), app_right)
    reject("data_type", store, make_patch(current, replace(bias, value=True)), bias_right)
    reject("unchanged", store, make_patch(current, app), app_right)
    wrong_edge = replace(app, steps=(Read(("missing",)), *app.steps[1:]))
    reject("read_target", store, make_patch(current, wrong_edge), app_right)
    undeclared_edge = replace(app, steps=linked.steps)
    reject("dependencies", store, make_patch(current, undeclared_edge), app_right)
    cycle = replace(sub, steps=(Call(APP, (), frozenset()),), contract=replace(
        sub.contract, dependencies=frozenset((APP,)),
    ))
    reject("cycle", store, make_patch(current, cycle), frozenset((STEP,)))
    assert store.read().run(APP, (2, 12), GRANTS, 10).values == (15, False)

    entries, roots = workload(3, facade_budget=5)
    constrained = Store(entries)
    head = constrained.read()
    previous = head.regions[SHARED]
    longer = replace(previous, steps=previous.steps + (Literal(Type.U24, 7),))
    patch = make_patch(head, longer)
    reject("region_budget", constrained, patch, frozenset((SHARED,)))
    try:
        validate_incremental(head, patch, frozenset((SHARED,)))
    except Rejected as error:
        assert error.region in roots  # The changed function itself meets its budget.

    repeated = (Literal(Type.U24, 1),) * 1024
    entries = tuple(Definition((f"limit_{n}",), empty_contract((), (), 1024), repeated, ())
                    for n in range(16))
    tail = Definition(("tail",), empty_contract((), (), 1), (), ())
    at_limit = Store(entries + (tail,))
    extra = make_patch(at_limit.read(), replace(tail, steps=repeated[:1]))
    reject("step_limit", at_limit, extra, frozenset((tail.id,)))
    return rejected


def case_sequences():
    random = Random(3016)
    entries, roots = workload(8)
    base = initial_snapshot(entries)
    store = Store(entries)
    for i in range(60):
        current = store.read()
        target = SHARED if i % 4 == 0 else (f"instance_{random.randrange(8)}",)
        last = current.regions[target].steps[0].value
        patch = make_patch(current, literal_edit(current, target, last + 1 + random.randrange(5)))
        rights = frozenset((target,))
        checked = validate_full(current, patch, rights)
        result = store.commit(patch, rights)
        assert result.snapshot == checked.snapshot and result.snapshot.version == i + 1
        assert len(result.checked) == (17 if target == SHARED else 2)
        for region, permissions in roots.items():
            old = current.run(region, (), permissions, 8)
            new = result.snapshot.run(region, (), permissions, 8)
            assert new == checked.snapshot.run(region, (), permissions, 8)
            assert (old != new) == (target == SHARED or target[0].split("_")[-1] == region[0].split("_")[-1])
    assert base.version == 0 and base.regions[SHARED].steps[0].value == 1
    return 60


def case_two_writers():
    entries, _ = workload(2)
    store = Store(entries)
    current = store.read()
    patches = (make_patch(current, literal_edit(current, SHARED, 2)),
               make_patch(current, replace(current.regions[UNUSED], value=1)))
    ready = Barrier(2)

    def submit(patch):
        ready.wait(timeout=5)
        try:
            return store.commit(patch, frozenset((patch.target.id,))).snapshot.version
        except Rejected as error:
            return error.code

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(submit, patches))
    assert results.count(1) == results.count("stale_version") == 1
    assert store.read().version == 1 and sum(store.read().generations.values()) == 1
    assert current.version == 0 and sum(current.generations.values()) == 0


if __name__ == "__main__":
    rejected = case_contracts()
    sequence = case_sequences()
    case_two_writers()
    print(f"M03_CONTRACTS: PASS rejected={rejected} sequence={sequence} competing_writers=2")
    benchmark()
