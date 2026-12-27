"""Deterministic differential benchmark for shared and isolated edits."""
import json
from dataclasses import is_dataclass, replace
from enum import Enum
from statistics import median
from time import perf_counter_ns

from m02.model import Add, Call, Contract, Datum, Definition, Literal, Permission, Port, Right, Type

from .snapshot import initial_snapshot
from .transform import Patch, validate_full, validate_incremental

SHARED, UNUSED = ("shared",), ("unused",)
U24 = Type.U24


def empty_contract(inputs, outputs, budget):
    return Contract(inputs, outputs, frozenset(), frozenset(), budget, frozenset())


def workload(size, facade_budget=8):
    shared = Definition(
        SHARED, empty_contract((U24,), (U24,), 4),
        (Literal(U24, 1), Add(Port(0), Port(0, 0))), (Port(0, 1),),
    )
    entries = [shared, Datum(UNUSED, U24, 0)]
    roots = {}
    for i in range(size):
        instance, facade = (f"instance_{i}",), (f"facade_{i}",)
        invoke_shared = Permission(Right.INVOKE, SHARED)
        invoke_instance = Permission(Right.INVOKE, instance)
        instance_rights = frozenset((invoke_shared,))
        facade_rights = frozenset((invoke_instance, invoke_shared))
        entries.append(Definition(
            instance, Contract((), (U24,), frozenset(), instance_rights, 6, frozenset((SHARED,))),
            (Literal(U24, i), Call(SHARED, (Port(0, 0),), frozenset())), (Port(0, 1),),
        ))
        entries.append(Definition(
            facade, Contract((), (U24,), frozenset(), facade_rights, facade_budget, frozenset((instance,))),
            (Call(instance, (), instance_rights),), (Port(0, 0),),
        ))
        roots[facade] = facade_rights | {Permission(Right.INVOKE, facade)}
    return tuple(entries), roots


def make_patch(base, replacement):
    dependencies = replacement.contract.dependencies if isinstance(replacement, Definition) else ()
    return Patch(base.version, base.token(replacement.id), replacement,
                 tuple(base.token(key) for key in sorted(dependencies)))


def literal_edit(base, key, new_value):
    definition = base.regions[key]
    return replace(definition, steps=(Literal(U24, new_value), *definition.steps[1:]))


def record_bytes(entry):
    """Stable JSON accounting for a single logical region."""
    def project(value):
        if isinstance(value, Enum):
            return value.value
        if isinstance(value, frozenset):
            return sorted((project(item) for item in value), key=lambda item: json.dumps(item, sort_keys=True))
        if isinstance(value, (tuple, list)):
            return [project(item) for item in value]
        if isinstance(value, dict):
            return {key: project(item) for key, item in value.items()}
        if is_dataclass(value):
            return {"kind": type(value).__name__, **project(vars(value))}
        return value

    return json.dumps(project(entry), sort_keys=True, separators=(",", ":")).encode()


def byte_span(before, after):
    start = 0
    while start < min(len(before), len(after)) and before[start] == after[start]:
        start += 1
    end_before, end_after = len(before), len(after)
    while end_before > start and end_after > start and before[end_before - 1] == after[end_after - 1]:
        end_before -= 1
        end_after -= 1
    return end_before - start, end_after - start


def check_result(base, edit, roots, expected_change):
    rights = frozenset((edit.id,))
    patch = make_patch(base, edit)
    full = validate_full(base, patch, rights)
    incremental = validate_incremental(base, patch, rights)
    assert incremental.snapshot == full.snapshot
    for key, grants in roots.items():
        before = base.run(key, (), grants, 8)
        after = incremental.snapshot.run(key, (), grants, 8)
        assert after == full.snapshot.run(key, (), grants, 8)
        assert (after.values != before.values) == expected_change(key)
    return patch, incremental, full


def benchmark(samples=15):
    print("instances,edit,path,revalidated,old_changed_bytes,new_changed_bytes,median_ns,p95_ns")
    comparisons = 0
    observed = 0
    for size in (8, 64, 512):
        entries, roots = workload(size)
        base = initial_snapshot(entries)
        for label, target in (("shared", SHARED), ("isolated", ("instance_0",))):
            edit = literal_edit(base, target, 2 if label == "shared" else 9)
            patch, inc, full = check_result(
                base, edit, roots, lambda key: label == "shared" or key == ("facade_0",),
            )
            observed += len(roots)
            assert len(inc.checked) == (2 * size + 1 if label == "shared" else 2)
            assert len(full.checked) == len(entries)
            old_bytes, new_bytes = byte_span(record_bytes(base.regions[target]), record_bytes(edit))
            rights = frozenset((target,))
            times = [[], []]
            validators = (validate_incremental, validate_full)
            for i in range(samples):
                results = [None, None]
                for j in (i % 2, (i + 1) % 2):
                    start = perf_counter_ns()
                    results[j] = validators[j](base, patch, rights)
                    times[j].append(perf_counter_ns() - start)
                assert results[0].snapshot == results[1].snapshot
                comparisons += 1
            for name, result, timings in zip(("incremental", "full"), (inc, full), times):
                p95 = sorted(timings)[(95 * samples + 99) // 100 - 1]
                print(size, label, name, len(result.checked), old_bytes, new_bytes,
                      int(median(timings)), p95, sep=",")
    print(f"M03_BENCHMARK: PASS comparisons={comparisons} observed_entries={observed}")
