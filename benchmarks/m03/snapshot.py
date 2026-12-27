"""Immutable published catalogs and their reverse dependency index."""
from dataclasses import dataclass
from types import MappingProxyType

from m02.execute import execute
from m02.model import Definition, ensure
from m02.validate import Plan, valid_id


class _ExecutionPlan(Plan):
    """Adapter for snapshots already validated by one of the M03 paths."""

    def __init__(self, regions, summaries):
        self._regions = regions
        self._summaries = summaries


def reverse_index(regions):
    index = {key: set() for key in regions}
    for key, entry in regions.items():
        if isinstance(entry, Definition):
            for dependency in entry.contract.dependencies:
                index[dependency].add(key)
    return {key: frozenset(users) for key, users in index.items()}


@dataclass(frozen=True)
class Token:
    id: tuple[str, ...]
    generation: int


@dataclass(frozen=True)
class Snapshot:
    version: int
    regions: MappingProxyType
    generations: MappingProxyType
    summaries: MappingProxyType
    dependents: MappingProxyType
    step_count: int

    def token(self, key):
        ensure(valid_id(key) and key in self.generations, "missing_region", key)
        return Token(key, self.generations[key])

    def run(self, key, args, grants, fuel):
        return execute(_ExecutionPlan(self.regions, self.summaries), key, args, grants, fuel)


def initial_snapshot(entries):
    plan = Plan(entries)
    regions = plan._regions
    return Snapshot(
        0, regions, MappingProxyType(dict.fromkeys(regions, 0)), plan._summaries,
        MappingProxyType(reverse_index(regions)),
        sum(len(region.steps) for region in regions.values() if isinstance(region, Definition)),
    )
