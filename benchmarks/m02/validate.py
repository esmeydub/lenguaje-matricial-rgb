"""Link a bounded region catalog and derive its contracts over the call DAG."""
from dataclasses import dataclass
from graphlib import CycleError, TopologicalSorter
from types import MappingProxyType

from .model import (
    MAX_BUDGET, MAX_DEPTH, MAX_PORTS, MAX_REGIONS, MAX_STEPS, MAX_TOTAL_STEPS,
    Add, Call, Contract, Datum, Definition, Less, Literal, Permission, Port, Read, Rejected,
    Right, Type, ensure, valid_value,
)


@dataclass(frozen=True)
class Summary:
    cost: int
    depth: int


def valid_segment(name):
    return (isinstance(name, str) and 0 < len(name) <= 32
            and name.isascii() and name.isidentifier())


def valid_id(key):
    return (isinstance(key, tuple) and 0 < len(key) <= 4
            and all(valid_segment(segment) for segment in key))


class Plan:
    def __init__(self, entries):
        ensure(isinstance(entries, tuple) and 0 < len(entries) <= MAX_REGIONS, "catalog_limit")
        regions = {}
        for entry in entries:
            ensure(isinstance(entry, (Definition, Datum)), "region_kind")
            ensure(valid_id(entry.id), "identity", entry.id)
            ensure(entry.id not in regions, "duplicate", entry.id)
            regions[entry.id] = entry

        graph = {}
        step_count = 0
        for key in sorted(regions):
            entry = regions[key]
            if len(key) > 1:
                ensure(isinstance(regions.get(key[:-1]), Definition), "parent", key)
            if isinstance(entry, Datum):
                ensure(valid_value(entry.type, entry.value), "data_type", key)
                continue
            validate_header(entry)
            step_count += len(entry.steps)
            ensure(step_count <= MAX_TOTAL_STEPS, "step_limit", key)
            calls = set()
            for index, step in enumerate(entry.steps):
                if isinstance(step, Call):
                    ensure(valid_id(step.region) and isinstance(regions.get(step.region), Definition),
                           "call_target", key, index)
                    calls.add(step.region)
                elif isinstance(step, Read):
                    ensure(valid_id(step.region) and isinstance(regions.get(step.region), Datum),
                           "read_target", key, index)
            graph[key] = tuple(sorted(calls))

        try:
            order = tuple(TopologicalSorter(graph).static_order())
        except CycleError as error:
            raise Rejected("cycle", error.args[1][0]) from None
        summaries = {}
        for key in order:
            summaries[key] = validate_body(regions[key], regions, summaries)
        self._regions = MappingProxyType(regions)
        self._summaries = MappingProxyType(summaries)

    def _region(self, key):
        ensure(valid_id(key) and key in self._regions, "missing_region", key)
        return self._regions[key]

    def select(self, parent, child):
        """Resolve a direct child by symbolic identity. This grants no rights."""
        ensure(isinstance(self._region(parent), Definition), "parent", parent)
        ensure(valid_segment(child), "selector", parent)
        return self._region(parent + (child,)).id

    def summary(self, key):
        ensure(isinstance(self._region(key), Definition), "call_target", key)
        return self._summaries[key]


def validate_header(entry):
    contract = entry.contract
    key = entry.id
    ensure(isinstance(contract, Contract), "contract", key)
    for signature in (contract.inputs, contract.outputs):
        ensure(isinstance(signature, tuple) and len(signature) <= MAX_PORTS
               and all(isinstance(kind, Type) for kind in signature), "signature", key)
    ensure(isinstance(entry.steps, tuple) and len(entry.steps) <= MAX_STEPS, "step_limit", key)
    ensure(isinstance(entry.outputs, tuple) and len(entry.outputs) == len(contract.outputs),
           "signature", key)
    ensure(type(contract.budget) is int and 0 <= contract.budget <= MAX_BUDGET, "region_budget", key)
    for ids in (contract.reads, contract.dependencies):
        ensure(isinstance(ids, frozenset) and len(ids) <= MAX_REGIONS and all(map(valid_id, ids)), "contract", key)
    ensure(valid_permissions(contract.permissions), "permission", key)


def valid_permissions(rights):
    return isinstance(rights, frozenset) and len(rights) <= 2 * MAX_REGIONS and all(
        isinstance(p, Permission) and isinstance(p.right, Right) and valid_id(p.region)
        for p in rights
    )


def port_type(port, inputs, results, key, index):
    ensure(isinstance(port, Port) and type(port.index) is int and port.index >= 0,
           "port", key, index)
    if port.step is None:
        ports = inputs
    else:
        ensure(type(port.step) is int and 0 <= port.step < len(results), "port", key, index)
        ports = results[port.step]
    ensure(port.index < len(ports), "port", key, index)
    return ports[port.index]


def validate_body(entry, regions, summaries):
    key, contract = entry.id, entry.contract
    results, reads, required, dependencies = [], set(), set(), set()
    cost, depth = len(entry.steps), 1

    for index, step in enumerate(entry.steps):
        def type_of(ref):
            return port_type(ref, contract.inputs, results, key, index)

        if isinstance(step, Literal):
            ensure(valid_value(step.type, step.value), "literal_type", key, index)
            outputs = (step.type,)
        elif isinstance(step, (Add, Less)):
            ensure(type_of(step.left) is Type.U24 and type_of(step.right) is Type.U24,
                   "operand_type", key, index)
            outputs = (Type.U24 if isinstance(step, Add) else Type.BOOL,)
        elif isinstance(step, Read):
            reads.add(step.region)
            required.add(Permission(Right.READ, step.region))
            dependencies.add(step.region)
            outputs = (regions[step.region].type,)
        elif isinstance(step, Call):
            callee = regions[step.region].contract
            ensure(isinstance(step.args, tuple) and len(step.args) == len(callee.inputs),
                   "call_signature", key, index)
            ensure(tuple(map(type_of, step.args)) == callee.inputs, "call_signature", key, index)
            ensure(valid_permissions(step.delegate) and step.delegate == callee.permissions,
                   "delegation", key, index)
            dependencies.add(step.region)
            reads.update(callee.reads)
            required.add(Permission(Right.INVOKE, step.region))
            required.update(step.delegate)
            summary = summaries[step.region]
            cost += summary.cost
            depth = max(depth, 1 + summary.depth)
            outputs = callee.outputs
        else:
            raise Rejected("instruction", key, index)
        results.append(outputs)

    expected = tuple(port_type(ref, contract.inputs, results, key, None) for ref in entry.outputs)
    ensure(expected == contract.outputs, "output_type", key)
    ensure(required == contract.permissions, "permission", key)
    ensure(reads == contract.reads, "effects", key)
    ensure(dependencies == contract.dependencies, "dependencies", key)
    ensure(cost <= contract.budget, "region_budget", key)
    ensure(depth <= MAX_DEPTH, "call_depth", key)
    return Summary(cost, depth)
