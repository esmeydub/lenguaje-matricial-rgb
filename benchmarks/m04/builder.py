"""Compile the two wire profiles into M02, under a host authority policy."""
from dataclasses import dataclass
from types import MappingProxyType

from m02.model import (
    MAX_BUDGET, MAX_PORTS, MAX_REGIONS, MAX_STEPS, MAX_TOTAL_STEPS, Add, Call,
    Contract, Datum, Definition, Less, Literal, Permission, Port, Read, Rejected, Right, Type,
)
from m02.validate import Plan, valid_id, valid_segment

from .schema import CONTRACT, MAX_BYTES, OPS, PROFILES, REGIONAL, canonical_json, decode_json, fail
from .wire import to_wire


def text(key):
    return "/".join(key)


def ref_read(ref, regional, names, at):
    if regional:
        if type(ref) is dict and set(ref) == {"arg"}:
            return Port(number(ref["arg"], MAX_PORTS - 1, at))
        fields(ref, ("node", "out"), at)
        name = ref["node"]
        if not valid_segment(name) or name not in names:
            fail("node_reference", **at)
        return Port(number(ref["out"], MAX_PORTS - 1, at), names[name])
    items(ref, 2, at)
    if len(ref) != 2:
        fail("reference_shape", **at)
    step, port = ref
    return Port(number(port, MAX_PORTS - 1, at), None if step is None else number(step, MAX_STEPS - 1, at))


def fields(obj, expected, at):
    if type(obj) is not dict or set(obj) != set(expected):
        fail("fields", **at)


def items(obj, maximum, at):
    if type(obj) is not list or len(obj) > maximum:
        fail("list", **at)
    return obj


def number(value, maximum, at):
    if type(value) is not int or not 0 <= value <= maximum:
        fail("number", **at)
    return value


def identity(value, at):
    key = tuple(value.split("/")) if isinstance(value, str) else ()
    if not valid_id(key):
        fail("identity", **at)
    return key


def read_enum(enum, value, at):
    try:
        return enum(value)
    except (TypeError, ValueError):
        fail("enum", **at)


def unique(values, at):
    result = frozenset(values)
    if len(result) != len(values):
        fail("duplicate_member", **at)
    return result


def permissions(raw, at):
    values = []
    for item in items(raw, 2 * MAX_REGIONS, at):
        fields(item, ("right", "region"), at)
        values.append(Permission(read_enum(Right, item["right"], at), identity(item["region"], at)))
    return unique(values, at)


def contract(raw, at):
    fields(raw, CONTRACT, at)
    data = {}
    for name, maximum in (("inputs", MAX_PORTS), ("outputs", MAX_PORTS),
                          ("reads", MAX_REGIONS), ("dependencies", MAX_REGIONS)):
        here = dict(at, field=name)
        values = items(raw[name], maximum, here)
        data[name] = (tuple(read_enum(Type, item, here) for item in values)
                      if name in ("inputs", "outputs")
                      else unique([identity(item, here) for item in values], here))
    data["budget"] = number(raw["budget"], MAX_BUDGET, dict(at, field="budget"))
    data["permissions"] = permissions(raw["permissions"], dict(at, field="permissions"))
    return Contract(**data)


def step_read(raw, regional, names, ceiling, at):
    op = raw.get("op") if type(raw) is dict else None
    if not isinstance(op, str) or op not in OPS:
        fail("operation", **at)
    fields(raw, ("op", *OPS[op], *(("id",) if regional else ())), at)

    def get(port):
        return ref_read(port, regional, names, at)

    if op == "literal":
        return Literal(read_enum(Type, raw["type"], at), raw["value"])
    if op in ("add", "less"):
        return (Add if op == "add" else Less)(get(raw["left"]), get(raw["right"]))
    target = identity(raw["region"], at)
    if op == "read":
        return Read(target)
    delegate = permissions(raw["delegate"], at)
    if not delegate <= ceiling:
        fail("authority", stage="policy", **at)
    return Call(target, tuple(map(get, items(raw["args"], MAX_PORTS, at))), delegate)


@dataclass(frozen=True)
class Artifact:
    entry: tuple[str, ...]
    regions: tuple[Definition | Datum, ...]
    plan: Plan

    def wire(self, profile=REGIONAL):
        return canonical_json(to_wire(self.regions, self.entry, profile))


class Builder:
    def __init__(self, authority):
        """Trusted host policy: allowed definitions and maximum rights per region."""
        self._authority = MappingProxyType({key: frozenset(rights) for key, rights in authority.items()})

    def build(self, raw, profile=None):
        return self.from_document(decode_json(raw), profile)

    def from_document(self, document, profile=None):
        fields(document, ("profile", "entry", "regions"), {})
        mode = document["profile"]
        if mode not in PROFILES or profile is not None and mode != profile:
            fail("profile", field="profile")
        regional = mode == REGIONAL
        entry = identity(document["entry"], {"field": "entry"})
        regions = []
        total = 0
        for raw in items(document["regions"], MAX_REGIONS, {"field": "regions"}):
            path = raw.get("id") if type(raw) is dict else None
            key = identity(path, {"field": "id"})
            at = {"region": path}
            if key not in self._authority:
                fail("catalog_authority", stage="policy", **at)
            if raw.get("kind") == "data":
                fields(raw, ("kind", "id", "type", "value"), at)
                regions.append(Datum(key, read_enum(Type, raw["type"], at), raw["value"]))
                continue
            fields(raw, ("kind", "id", "contract", "steps", "outputs"), at)
            if raw["kind"] != "definition":
                fail("region_kind", **at)
            interface = contract(raw["contract"], at)
            ceiling = self._authority[key]
            if not interface.permissions <= ceiling:
                fail("authority", stage="policy", **at)
            source = items(raw["steps"], MAX_STEPS, at)
            total += len(source)
            if total > MAX_TOTAL_STEPS:
                fail("step_limit", **at)
            names, steps = {}, []
            for index, step in enumerate(source):
                label = step.get("id") if regional and type(step) is dict else index
                where = dict(at, step=label if valid_segment(label) else index)
                steps.append(step_read(step, regional, names, ceiling, where))
                if regional:
                    if not valid_segment(label) or label in names:
                        fail("node_identity", **where)
                    names[label] = index
            outputs = tuple(ref_read(ref, regional, names, dict(at, field="outputs"))
                            for ref in items(raw["outputs"], MAX_PORTS, at))
            regions.append(Definition(key, interface, tuple(steps), outputs))

        try:
            ordered = tuple(sorted(regions, key=lambda region: region.id))
            plan = Plan(ordered)
            if not isinstance(plan._region(entry), Definition):
                fail("entry_kind", stage="semantic", region=text(entry))
        except Rejected as error:
            location = text(error.region) if error.region else None
            label = error.step
            for raw in document["regions"]:
                if regional and raw["id"] == location and type(label) is int:
                    label = raw["steps"][label]["id"]
                    break
            fail(error.code, stage="semantic", region=location, step=label)
        result = Artifact(entry, ordered, plan)
        if len(result.wire()) > MAX_BYTES:
            fail("artifact_limit", field="regions")
        return result
