"""Contract tests for M02's typed regions and reference graph."""
from dataclasses import replace
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "benchmarks"))

from m02.execute import execute
from m02.experiment import (
    APP, BIAS, GRANTS, INVOKE_STEP, READ_BIAS, READ_SEED, SEED, STEP, benchmark,
    compare_one, fixture,
)
from m02.model import (
    MAX_BUDGET, MAX_U24, Add, Call, Contract, Datum, Definition, Literal, Permission,
    Port, Read, Rejected, Right, Type,
)
from m02.validate import Plan


def check_contracts():
    app, sub, seed, bias = fixture()
    entries = (bias, sub, seed, app)
    plan = Plan(entries)
    args = (2, 12)
    assert plan.select(APP, "step") == STEP
    assert plan.select(STEP, "bias") == BIAS
    assert plan.summary(APP).cost == 9 and plan.summary(APP).depth == 2
    assert execute(plan, APP, args, GRANTS, 9).values == (11, True)
    assert execute(plan, APP, args, GRANTS, 8).error == "fuel"
    assert execute(plan, APP, args, GRANTS, 8).reads == (SEED, BIAS, BIAS)
    assert execute(plan, APP, (MAX_U24, 0), GRANTS, 9).values is None
    own_grants = frozenset((INVOKE_STEP, READ_BIAS))
    assert execute(plan, STEP, (3,), own_grants, 2).values == (4,)

    select_id = ("choose",)
    select = Definition(
        select_id, Contract((Type.BOOL,), (Type.BOOL,), frozenset(), frozenset(), 0, frozenset()),
        (), (Port(0),),
    )
    assert execute(Plan((select,)), select_id, (True,),
                   frozenset((Permission(Right.INVOKE, select_id),)), 0).values == (True,)

    bundle_id = ("bundle",)
    bundle = Definition(
        bundle_id, Contract((Type.U24, Type.U24), (Type.U24, Type.U24), frozenset(),
                            frozenset(), 1, frozenset()),
        (Literal(Type.U24, 2),), (Port(0, 0), Port(1)),
    )
    combine_id = ("combine",)
    combine = Definition(
        combine_id, Contract((Type.U24, Type.U24), (Type.U24,), frozenset(),
                             frozenset((Permission(Right.INVOKE, bundle_id),)), 3,
                             frozenset((bundle_id,))),
        (Call(bundle_id, (Port(0), Port(1)), frozenset()), Add(Port(0, 0), Port(1, 0))),
        (Port(0, 1),),
    )
    compose = Plan((combine, bundle))
    assert execute(compose, combine_id, (4, 5), combine.contract.permissions
                   | {Permission(Right.INVOKE, combine_id)}, 3).values == (7,)

    rejected = 0

    def reject(code, action, location=None):
        nonlocal rejected
        try:
            action()
        except Rejected as error:
            assert error.code == code, (code, error)
            if location is not None:
                assert (error.region, error.step) == location, error
            rejected += 1
        else:
            raise AssertionError(f"se aceptó {code}")

    def broken_app(**changes):
        return Plan((replace(app, **changes), sub, seed, bias))

    def broken_contract(**changes):
        return broken_app(contract=replace(app.contract, **changes))

    def broken_step(index, step):
        return broken_app(steps=app.steps[:index] + (step,) + app.steps[index + 1:])

    reject("catalog_limit", lambda: Plan(()))
    reject("duplicate", lambda: Plan(entries + (app,)))
    reject("identity", lambda: Plan((replace(app, id=("..",)),)))
    reject("parent", lambda: Plan((app, replace(seed, id=SEED + ("child",)), bias, sub, seed)))
    reject("data_type", lambda: Plan((app, sub, replace(seed, value=True), bias)))
    reject("data_type", lambda: Plan((app, sub, replace(seed, value=MAX_U24 + 1), bias)))
    reject("missing_region", lambda: plan.select(APP, "bias"))
    reject("selector", lambda: plan.select(APP, "step/bias"))
    reject("selector", lambda: plan.select(APP, ".."))
    reject("parent", lambda: plan.select(SEED, "step"))
    reject("call_target", lambda: broken_step(1, replace(app.steps[1], region=SEED)), (APP, 1))
    reject("call_target", lambda: broken_step(1, replace(app.steps[1], region=("other",))))
    reject("read_target", lambda: broken_step(0, Read(STEP)))
    reject("call_signature", lambda: broken_step(1, replace(app.steps[1], args=())))
    bool_sub = replace(sub, contract=replace(sub.contract, inputs=(Type.BOOL,)),
                       steps=(Read(BIAS),), outputs=(Port(0, 0),))
    reject("call_signature", lambda: Plan((app, bool_sub, seed, bias)), (APP, 1))
    reject("port", lambda: broken_step(1, replace(app.steps[1], args=(Port(0, 2),))))
    reject("port", lambda: broken_step(1, replace(app.steps[1], args=(Port(1, 0),))))
    reject("port", lambda: broken_app(outputs=(Port(-1), Port(0, 4))))
    reject("operand_type", lambda: Plan((
        replace(app, contract=replace(app.contract, inputs=(Type.U24, Type.BOOL))), sub, seed, bias,
    )))
    reject("output_type", lambda: broken_app(outputs=(Port(0, 4), Port(0, 3))))
    reject("literal_type", lambda: broken_step(3, Literal(Type.U24, True)))
    reject("delegation", lambda: broken_step(1, replace(app.steps[1], delegate=frozenset())))
    reject("delegation", lambda: broken_step(1, replace(app.steps[1], delegate=GRANTS)))
    reject("permission", lambda: broken_contract(permissions=app.contract.permissions - {INVOKE_STEP}))
    reject("permission", lambda: broken_contract(permissions=app.contract.permissions - {READ_BIAS}))
    reject("permission", lambda: broken_contract(permissions=app.contract.permissions
                                                   | {Permission(Right.INVOKE, APP)}))
    reject("effects", lambda: broken_contract(reads=frozenset((SEED,))))
    reject("dependencies", lambda: broken_contract(dependencies=frozenset((STEP,))))
    reject("dependencies", lambda: broken_contract(dependencies=frozenset((STEP, SEED, BIAS))))
    reject("region_budget", lambda: broken_contract(budget=8))
    reject("region_budget", lambda: broken_contract(budget=True))
    reject("region_budget", lambda: broken_contract(budget=MAX_BUDGET + 1))
    reject("region_budget", lambda: Plan((app, replace(sub, contract=replace(sub.contract, budget=1)),
                                          seed, bias)))
    reject("cycle", lambda: broken_step(1, replace(app.steps[1], region=APP)))
    reject("cycle", lambda: Plan((app, replace(sub, steps=(Call(APP, (), frozenset()),)), seed, bias)))
    reject("entry_authority", lambda: execute(plan, APP, args, GRANTS - {READ_BIAS}, 9))
    reject("entry_authority", lambda: execute(plan, APP, args, (GRANTS - {READ_BIAS})
                                              | {Permission(Right.INVOKE, BIAS)}, 9))
    reject("entry_authority", lambda: execute(plan, APP, args, app.contract.permissions, 9))
    reject("entry_authority", lambda: execute(plan, plan.select(APP, "step"), (3,), GRANTS - {INVOKE_STEP}, 2))
    reject("entry_signature", lambda: execute(plan, APP, (True, 1), GRANTS, 9))
    reject("entry_signature", lambda: execute(plan, APP, (0,), GRANTS, 9))
    reject("fuel_range", lambda: execute(plan, APP, args, GRANTS, MAX_BUDGET + 1))
    reject("fuel_range", lambda: execute(plan, APP, args, GRANTS, -1))
    reject("fuel_range", lambda: execute(plan, APP, args, GRANTS, True))
    reject("unvalidated", lambda: execute(entries, APP, args, GRANTS, 9))

    def chain(length):
        output = ()
        for i in reversed(range(length)):
            path, target = (f"f{i}",), (f"f{i + 1}",)
            child = output[0] if output else None
            delegate = child.contract.permissions if child else frozenset()
            permissions = delegate | {Permission(Right.INVOKE, target)} if child else delegate
            contract = Contract((), (), frozenset(), frozenset(permissions), length - i - 1,
                                frozenset((target,)) if child else frozenset())
            output = (Definition(path, contract, (Call(target, (), delegate),) if child else (), ()),) + output
        return output

    deep = chain(16)
    deep_plan = Plan(deep)
    assert deep_plan.summary(("f0",)).depth == 16
    assert execute(deep_plan, ("f0",), (), deep[0].contract.permissions
                   | {Permission(Right.INVOKE, ("f0",))}, 15).values == ()
    reject("call_depth", lambda: Plan(chain(17)))

    cases = 0
    for a in (0, 1, 10, 100, MAX_U24 - 10, MAX_U24 - 9, MAX_U24 - 1, MAX_U24):
        for b in (0, 1, 9, 10, 100, MAX_U24):
            for fuel in range(11):
                compare_one(plan, (a, b), fuel)
                cases += 1
    print(f"M02_CONTRACTS: PASS rejected={rejected} oracle={cases}")


if __name__ == "__main__":
    check_contracts()
    benchmark()
