"""Host-authorized, versioned publication of F13 component batches."""
from dataclasses import dataclass, replace
from hashlib import sha256
import json
from pathlib import Path
import sys
from threading import Lock
from types import MappingProxyType

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "component_authoring"))

from authoring import MAX_BYTES, Task, assemble
from link import link, path
from m02.model import Definition, Rejected, ensure
from m03.snapshot import Snapshot, Token
from system import System


def canonical(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf8")


@dataclass(frozen=True)
class Proposal:
    base_version: int
    target: Token
    references: tuple[Token, ...]
    raw: str


@dataclass(frozen=True)
class Delivery:
    # The host supplies the actor separately from the proposal bytes.
    actor: str
    proposal: Proposal


@dataclass(frozen=True)
class Change:
    actor: str
    region: tuple[str, ...]
    generation: int
    proposal_sha256: str
    component_sha256: str


@dataclass(frozen=True)
class Release:
    catalog_bytes: bytes
    snapshot: Snapshot
    exports: frozenset
    publisher: str | None
    changes: tuple[Change, ...]

    def run(self, key, operands, grants, fuel):
        ensure(key in self.exports, "private_entry", key)
        return self.snapshot.run(key, operands, grants, fuel)


def dependencies(snapshot, target):
    initial = snapshot.regions.get(target)
    ensure(isinstance(initial, Definition), "component_target", target)
    pending = list(initial.contract.dependencies)
    seen = set()
    while pending:
        key = pending.pop()
        if key in seen:
            continue
        seen.add(key)
        node = snapshot.regions[key]
        if isinstance(node, Definition):
            pending.extend(node.contract.dependencies)
    return tuple(snapshot.token(key) for key in sorted(seen))


def draft(release, region, raw):
    target = release.snapshot.token(region)
    return Proposal(release.snapshot.version, target, dependencies(release.snapshot, region), raw)


def component(catalog, key):
    module, name = key
    for entry in catalog["modules"]:
        if entry["name"] == module:
            for i, item in enumerate(entry["components"]):
                if item["name"] == name:
                    return entry["components"], i
    raise Rejected("component_target", key)


class Workspace:
    def __init__(self, bundle, editor_tasks, publishers, check):
        tasks = {}
        for editor, task in editor_tasks:
            ensure(type(editor) is str and editor and isinstance(task, Task) and task.edit, "editor_policy")
            region = path(task.entry)
            ensure(len(region) == 2 and (editor, region) not in tasks, "editor_policy", region)
            tasks[(editor, region)] = task
        self._tasks = MappingProxyType(tasks)
        self._publishers = frozenset(publishers)
        self._check = check
        catalog = link(bundle)
        self._head = Release(canonical(bundle), System(catalog).read(), catalog.exports, None, ())
        self._lock = Lock()

    def read(self):
        with self._lock:
            return self._head

    def _admit(self, base, delivery, targets):
        ensure(isinstance(delivery, Delivery) and isinstance(delivery.proposal, Proposal), "invalid_delivery")
        draft = delivery.proposal
        ensure(isinstance(draft.target, Token) and isinstance(draft.target.id, tuple)
               and len(draft.target.id) == 2 and all(type(x) is str for x in draft.target.id), "invalid_token")
        region = draft.target.id
        ensure(type(delivery.actor) is str and (delivery.actor, region) in self._tasks, "edit_authority", region)
        ensure(region not in targets, "merge_conflict", region)
        ensure(type(draft.base_version) is int and draft.base_version == base.version, "stale_version", region)
        ensure(type(draft.target.generation) is int and draft.target == base.token(region), "stale_region", region)
        ensure(type(draft.references) is tuple and all(isinstance(ref, Token) and type(ref.generation) is int
               for ref in draft.references), "invalid_references", region)
        ensure(draft.references == dependencies(base, region), "stale_dependencies", region)
        ensure(type(draft.raw) is str and len(draft.raw) <= MAX_BYTES, "invalid_proposal", region)
        return self._tasks[(delivery.actor, region)]

    def publish(self, publisher, deliveries):
        with self._lock:
            ensure(type(publisher) is str and publisher in self._publishers, "publish_authority")
            ensure(type(deliveries) is tuple and 0 < len(deliveries) <= len(self._tasks), "invalid_batch")
            head = self._head
            old = head.snapshot
            original = json.loads(head.catalog_bytes)
            candidate = json.loads(head.catalog_bytes)
            targets, accepted, changes = set(), [], []
            for delivery in deliveries:
                task = self._admit(old, delivery, targets)
                key = delivery.proposal.target.id
                accepted.append((key, delivery, task))
                targets.add(key)
            for region, delivery, task in sorted(accepted, key=lambda item: item[0]):
                raw = delivery.proposal.raw
                doc, _, diag, _ = assemble(raw, "structured", task, original)
                if diag:
                    raise Rejected(diag.code, region, diag.location)
                authored, src = component(doc, region)
                dest, index = component(candidate, region)
                dest[index] = authored[src]
                changes.append(Change(delivery.actor, region, old.token(region).generation + 1,
                                      sha256(raw.encode()).hexdigest(), sha256(canonical(dest[index])).hexdigest()))
            catalog = link(candidate)
            new = System(catalog).read()
            ensure(new.regions.keys() == old.regions.keys() and catalog.exports == head.exports, "catalog_change")
            for key, entry in new.regions.items():
                if key in targets:
                    ensure(isinstance(entry, Definition) and entry.contract == old.regions[key].contract,
                           "component_contract", key)
                else:
                    ensure(entry == old.regions[key], "merge_scope", key)
            generations = dict(old.generations)
            for key in targets:
                generations[key] += 1
            snapshot = replace(new, version=old.version + 1, generations=MappingProxyType(generations))
            release = Release(canonical(candidate), snapshot, catalog.exports, publisher, tuple(changes))
            self._check(release)
            self._head = release
            return release
