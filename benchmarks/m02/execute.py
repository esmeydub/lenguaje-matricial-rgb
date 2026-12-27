"""Execute a validated plan with explicit entry authority and shared fuel."""
from dataclasses import dataclass

from .model import (
    MAX_BUDGET, MAX_U24, Add, Call, Definition, Less, Literal, Permission, Read,
    Right, ensure, valid_value,
)
from .validate import Plan, valid_permissions


@dataclass(frozen=True)
class Outcome:
    values: tuple[int | bool, ...] | None
    error: str | None
    remaining: int
    reads: tuple[tuple[str, ...], ...]


class Stop(Exception):
    pass


def execute(plan, region, args, grants, fuel):
    ensure(isinstance(plan, Plan), "unvalidated")
    entry = plan._region(region)
    ensure(isinstance(entry, Definition), "call_target", region)
    contract = entry.contract
    ensure(valid_permissions(grants) and Permission(Right.INVOKE, region) in grants
           and contract.permissions <= grants, "entry_authority", region)
    ensure(isinstance(args, tuple) and len(args) == len(contract.inputs)
           and all(valid_value(t, v) for t, v in zip(contract.inputs, args)), "entry_signature", region)
    ensure(type(fuel) is int and 0 <= fuel <= MAX_BUDGET, "fuel_range", region)
    trace = []

    def invoke(definition, inputs, authority):
        nonlocal fuel
        results = []

        def load(port):
            return (inputs if port.step is None else results[port.step])[port.index]

        for step in definition.steps:
            if fuel == 0:
                raise Stop("fuel")
            fuel -= 1
            if isinstance(step, Literal):
                values = (step.value,)
            elif isinstance(step, Add):
                result = load(step.left) + load(step.right)
                if result > MAX_U24:
                    raise Stop("overflow")
                values = (result,)
            elif isinstance(step, Less):
                values = (load(step.left) < load(step.right),)
            elif isinstance(step, Read):
                ensure(Permission(Right.READ, step.region) in authority, "read_authority", definition.id)
                trace.append(step.region)
                values = (plan._region(step.region).value,)
            else:
                assert isinstance(step, Call)
                ensure(Permission(Right.INVOKE, step.region) in authority
                       and step.delegate <= authority, "call_authority", definition.id)
                values = invoke(plan._region(step.region), tuple(map(load, step.args)), step.delegate)
            results.append(values)
        return tuple(map(load, definition.outputs))

    try:
        output = invoke(entry, args, contract.permissions)
        return Outcome(output, None, fuel, tuple(trace))
    except Stop as stop:
        return Outcome(None, str(stop), fuel, tuple(trace))
