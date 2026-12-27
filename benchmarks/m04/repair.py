"""Deterministic surface repair and single-region publication through M03."""
from dataclasses import dataclass

from m02.model import Definition, Rejected
from m03.transform import Patch

from .builder import Artifact, text
from .schema import MAX_BYTES, REGIONAL, SSA, Diagnostic, Invalid, decode_json, fail


@dataclass(frozen=True)
class Attempt:
    artifact: Artifact | None
    first: Diagnostic | None
    error: Diagnostic | None
    repairs: tuple[str, ...] = ()


def _unwrap(raw):
    if not isinstance(raw, str) or len(raw) > MAX_BYTES:
        return raw, False
    lines = raw.strip().splitlines()
    if len(lines) >= 3 and lines[0] in ("```json", "```") and lines[-1] == "```":
        return "\n".join(lines[1:-1]), True
    return raw, False


def _fill_ports(document):
    if type(document) is not dict or document.get("profile") not in (REGIONAL, SSA):
        return 0
    regional = document["profile"] == REGIONAL
    directory = document.get("regions")
    if type(directory) is not list:
        return 0
    arities = {}
    for region in directory:
        if type(region) is dict and isinstance(region.get("id"), str):
            contract = region.get("contract")
            if type(contract) is dict and type(contract.get("outputs")) is list:
                arities[region["id"]] = len(contract["outputs"])

    repaired = 0
    for region in directory:
        if type(region) is not dict or type(region.get("steps")) is not list:
            continue
        names, slots = {}, []

        def fill(ref):
            nonlocal repaired
            if regional and type(ref) is dict and set(ref) == {"node"}:
                name = ref["node"]
                if isinstance(name, str) and names.get(name) == 1:
                    ref["out"] = 0
                    repaired += 1
            elif not regional and type(ref) is list and len(ref) == 1:
                index = ref[0]
                if type(index) is int and 0 <= index < len(slots) and slots[index] == 1:
                    ref.append(0)
                    repaired += 1

        for step in region["steps"]:
            if type(step) is not dict:
                slots.append(None)
                continue
            op = step.get("op")
            if op in ("add", "less"):
                fill(step.get("left"))
                fill(step.get("right"))
            if op == "call" and type(step.get("args")) is list:
                for arg in step["args"]:
                    fill(arg)
            size = 1 if op in ("literal", "add", "less", "read") else None
            if op == "call" and isinstance(step.get("region"), str):
                size = arities.get(step["region"])
            slots.append(size)
            if isinstance(step.get("id"), str):
                names[step["id"]] = size
        if type(region.get("outputs")) is list:
            for port in region["outputs"]:
                fill(port)
    return repaired


def construct(builder, raw, profile, repair=True):
    try:
        return Attempt(builder.build(raw, profile), None, None)
    except Invalid as error:
        first = error.diagnostic
    if not repair or first.stage not in ("syntax", "shape") or first.code == "payload_limit":
        return Attempt(None, first, first)

    repaired_raw, fence = _unwrap(raw)
    changes = ["json_fence"] if fence else []
    try:
        document = decode_json(repaired_raw)
        ports = _fill_ports(document)
        if ports:
            changes.append(f"unique_port:{ports}")
        if not changes:
            return Attempt(None, first, first)
        return Attempt(builder.from_document(document, profile), first, None, tuple(changes))
    except Invalid as error:
        return Attempt(None, first, error.diagnostic, tuple(changes))


def publish_edit(store, base, target, artifact, editable):
    proposed = {entry.id: entry for entry in artifact.regions}
    if proposed.keys() != base.regions.keys() or target not in proposed:
        fail("catalog_shape", stage="transaction", region=text(target))
    changed = {key for key in proposed if proposed[key] != base.regions[key]}
    if changed != {target}:
        fail("edit_scope", stage="transaction", region=text(target))
    entry = proposed[target]
    dependencies = entry.contract.dependencies if isinstance(entry, Definition) else ()
    try:
        patch = Patch(base.version, base.token(target), entry, tuple(base.token(key) for key in sorted(dependencies)))
        return store.commit(patch, editable)
    except Rejected as error:
        fail(error.code, stage="transaction", region=text(error.region or target), step=error.step)
