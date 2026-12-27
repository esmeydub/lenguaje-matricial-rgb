"""Admission and two validation paths for a single-region replacement."""
from dataclasses import dataclass
from graphlib import CycleError, TopologicalSorter
from types import MappingProxyType

from m02.model import MAX_TOTAL_STEPS, Call, Datum, Definition, Read, Rejected, ensure, valid_value
from m02.validate import Plan, valid_id, validate_body, validate_header

from .snapshot import Snapshot, Token, reverse_index


@dataclass(frozen=True)
class Patch:
    version: int
    target: Token
    replacement: Definition | Datum
    references: tuple[Token, ...] = ()


@dataclass(frozen=True)
class Validation:
    snapshot: Snapshot
    checked: frozenset


def admit(base, patch, editable):
    ensure(isinstance(patch, Patch), "patch")
    ensure(type(patch.version) is int and patch.version == base.version, "stale_version")
    key = check_token(base, patch.target)
    ensure(isinstance(editable, frozenset) and key in editable, "edit_authority", key)
    original, proposed = base.regions[key], patch.replacement
    ensure(type(proposed) is type(original) and proposed.id == key, "identity_change", key)
    ensure(proposed != original, "unchanged", key)
    if isinstance(proposed, Datum):
        ensure(proposed.type is original.type, "signature_change", key)
        dependencies = frozenset()
    else:
        validate_header(proposed)
        before, after = original.contract, proposed.contract
        ensure((after.inputs, after.outputs) == (before.inputs, before.outputs), "signature_change", key)
        ensure(after.permissions == before.permissions, "permission_change", key)
        ensure(after.reads == before.reads, "effect_change", key)
        ensure(after.budget == before.budget, "budget_change", key)
        dependencies = after.dependencies

    ensure(isinstance(patch.references, tuple) and len(patch.references) == len(dependencies),
           "reference_set", key)
    references = [check_token(base, ref) for ref in patch.references]
    ensure(dependencies == frozenset(references), "reference_set", key)
    return key


def check_token(base, token):
    ensure(isinstance(token, Token) and valid_id(token.id)
           and token.id in base.generations, "missing_reference")
    ensure(type(token.generation) is int and base.generations[token.id] == token.generation,
           "stale_reference", token.id)
    return token.id


def publishable(base, key, regions, summaries, index, step_count):
    generations = dict(base.generations)
    generations[key] += 1
    return Snapshot(base.version + 1, MappingProxyType(regions), MappingProxyType(generations),
                    MappingProxyType(summaries), MappingProxyType(index), step_count)


def validate_full(base, patch, editable):
    key = admit(base, patch, editable)
    regions = dict(base.regions)
    regions[key] = patch.replacement
    plan = Plan(tuple(regions.values()))
    result = publishable(
        base, key, regions, dict(plan._summaries), reverse_index(regions),
        sum(len(r.steps) for r in regions.values() if isinstance(r, Definition)),
    )
    return Validation(result, frozenset(regions))


def invalidate(dependents, key):
    affected, pending = {key}, [key]
    while pending:
        for user in dependents[pending.pop()]:
            if user not in affected:
                affected.add(user)
                pending.append(user)
    return affected


def call_edges(entry, regions, affected):
    edges = set()
    for index, step in enumerate(entry.steps):
        if isinstance(step, Call):
            ensure(valid_id(step.region) and isinstance(regions.get(step.region), Definition),
                   "call_target", entry.id, index)
            if step.region in affected:
                edges.add(step.region)
        elif isinstance(step, Read):
            ensure(valid_id(step.region) and isinstance(regions.get(step.region), Datum),
                   "read_target", entry.id, index)
    return tuple(sorted(edges))


def validate_incremental(base, patch, editable):
    key = admit(base, patch, editable)
    proposed = patch.replacement
    regions = dict(base.regions)
    regions[key] = proposed
    affected = invalidate(base.dependents, key)
    summaries, index = dict(base.summaries), dict(base.dependents)
    step_count = base.step_count
    if isinstance(proposed, Datum):
        ensure(valid_value(proposed.type, proposed.value), "data_type", key)
    else:
        step_count += len(proposed.steps) - len(base.regions[key].steps)
        ensure(step_count <= MAX_TOTAL_STEPS, "step_limit", key)

    graph = {k: call_edges(regions[k], regions, affected) for k in sorted(affected)
             if isinstance(regions[k], Definition)}
    try:
        order = tuple(TopologicalSorter(graph).static_order())
    except CycleError as error:
        raise Rejected("cycle", error.args[1][0]) from None
    for k in order:
        summaries[k] = validate_body(regions[k], regions, summaries)

    if isinstance(proposed, Definition):
        before = base.regions[key].contract.dependencies
        after = proposed.contract.dependencies
        for dependency in before - after:
            index[dependency] = index[dependency] - {key}
        for dependency in after - before:
            index[dependency] = index[dependency] | {key}
    return Validation(publishable(base, key, regions, summaries, index, step_count), frozenset(affected))
