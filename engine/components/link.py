"""Validate and link the F12 module envelope into the existing regional IR."""
import json
from dataclasses import dataclass
from graphlib import CycleError, TopologicalSorter
from pathlib import Path
from types import MappingProxyType

from m02.model import (MAX_REGIONS, MAX_STEPS, Add, Call, Contract, Datum, Definition, Less,
                       Literal, Permission, Port, Read, Rejected, Right, Type, ensure)
from m02.validate import valid_id, valid_segment

MAX_BYTES = 1 << 20


def fields(obj, names):
    ensure(type(obj) is dict and obj.keys() == set(names.split()), "component_fields")
    return obj


def array(obj, maximum):
    ensure(type(obj) is list and len(obj) <= maximum, "component_array")
    return obj


def path(text):
    ensure(type(text) is str and len(text) <= 131, "component_id")
    key = tuple(text.split("/"))
    ensure(valid_id(key), "component_id", key)
    return key


def segment(text):
    ensure(valid_segment(text), "module_id")
    return text


def kind(value):
    try:
        return Type(value)
    except (ValueError, TypeError):
        raise Rejected("component_type") from None


def port(value):
    ensure(type(value) is list and len(value) == 2, "component_port")
    step, index = value
    ensure(type(index) is int and (step is None or type(step) is int), "component_port")
    return Port(index, step)


def _unique(pairs):
    out = {}
    for key, value in pairs:
        ensure(key not in out, "duplicate_json_key")
        out[key] = value
    return out


def read(bundle):
    with Path(bundle).open("rb") as stream:
        data = stream.read(MAX_BYTES + 1)
    ensure(len(data) <= MAX_BYTES, "component_file_size")
    try:
        return json.loads(data.decode("utf-8"), object_pairs_hook=_unique)
    except (UnicodeError, json.JSONDecodeError, RecursionError) as error:
        raise Rejected("component_json") from error


@dataclass(frozen=True)
class Module:
    name: str
    imports: MappingProxyType
    exports: frozenset


@dataclass(frozen=True)
class Catalog:
    modules: MappingProxyType
    entries: tuple
    exports: frozenset


def compile_steps(owner, body, imports, used):
    steps = []
    for row in array(body, MAX_STEPS):
        ensure(type(row) is list and row and type(row[0]) is str, "component_instruction", owner)
        op, *args = row
        if op == "literal" and len(args) == 2:
            steps.append(Literal(kind(args[0]), args[1]))
        elif op in ("add", "less") and len(args) == 2:
            steps.append((Add if op == "add" else Less)(*map(port, args)))
        elif op == "read" and len(args) == 1:
            steps.append(Read(owner[:1] + path(args[0])))
        elif op == "call" and len(args) == 2 and type(args[0]) is str:
            name = args[0]
            if name.startswith("@"):
                alias = segment(name[1:])
                ensure(alias in imports, "missing_import", owner)
                used.add(alias)
                target = imports[alias]
            else:
                target = owner[:1] + path(name)
            steps.append(Call(target, tuple(map(port, array(args[1], 16))), frozenset()))
        else:
            raise Rejected("component_instruction", owner)
    return tuple(steps)


def link(bundle):
    fields(bundle, "format modules")
    ensure(bundle["format"] == "MRG-COMPONENTS-1", "component_format")
    modules, pending, resources = {}, {}, {}
    for raw in array(bundle["modules"], MAX_REGIONS):
        fields(raw, "name imports exports resources components")
        name = segment(raw["name"])
        ensure(name not in modules, "duplicate_module", (name,))
        ensure(type(raw["imports"]) is dict and len(raw["imports"]) <= MAX_REGIONS, "component_imports")
        imports = {segment(alias): path(target) for alias, target in raw["imports"].items()}
        ensure(all(target[0] != name for target in imports.values()), "local_import", (name,))
        exports = tuple((name,) + path(x) for x in array(raw["exports"], MAX_REGIONS))
        ensure(len(set(exports)) == len(exports), "duplicate_export", (name,))
        modules[name] = Module(name, MappingProxyType(imports), frozenset(exports))
        pending[(name,)] = ((), (), 0, (), ())
        used = set()
        for entry in array(raw["components"], MAX_REGIONS):
            fields(entry, "name inputs outputs budget body result")
            key = (name,) + path(entry["name"])
            ensure(valid_id(key) and key not in pending, "duplicate_component", key)
            steps = compile_steps(key, entry["body"], imports, used)
            pending[key] = (tuple(map(kind, array(entry["inputs"], 16))),
                            tuple(map(kind, array(entry["outputs"], 16))), entry["budget"], steps,
                            tuple(map(port, array(entry["result"], 16))))
        for entry in array(raw["resources"], MAX_REGIONS):
            fields(entry, "name type value")
            key = (name,) + path(entry["name"])
            ensure(valid_id(key) and key not in pending and key not in resources, "duplicate_resource", key)
            resources[key] = Datum(key, kind(entry["type"]), entry["value"])
        ensure(used == imports.keys(), "unused_import", (name,))
        ensure(len(pending) + len(resources) <= MAX_REGIONS, "catalog_limit")
        ensure(all(key in pending for key in exports), "missing_export", (name,))
    exports = frozenset(key for module in modules.values() for key in module.exports)
    ensure(exports, "missing_exports")
    for module in modules.values():
        ensure(all(key in exports for key in module.imports.values()), "private_import", (module.name,))

    graph = {}
    for key, (_, _, _, steps, _) in pending.items():
        calls = {step.region for step in steps if isinstance(step, Call)}
        ensure(calls <= pending.keys(), "call_target", key)
        ensure(all(step.region in resources for step in steps if isinstance(step, Read)), "read_target", key)
        graph[key] = sorted(calls)
    try:
        order = tuple(TopologicalSorter(graph).static_order())
    except CycleError as error:
        raise Rejected("cycle", error.args[1][0]) from None

    entries = dict(resources)
    for key in order:
        inputs, outputs, budget, steps, result = pending[key]
        reads, rights, direct, linked = set(), set(), set(), []
        for step in steps:
            if isinstance(step, Read):
                reads.add(step.region)
                rights.add(Permission(Right.READ, step.region))
                direct.add(step.region)
            elif isinstance(step, Call):
                contract = entries[step.region].contract
                step = Call(step.region, step.args, contract.permissions)
                reads.update(contract.reads)
                rights.update(contract.permissions)
                rights.add(Permission(Right.INVOKE, step.region))
                direct.add(step.region)
            linked.append(step)
        entries[key] = Definition(key, Contract(inputs, outputs, frozenset(reads), frozenset(rights),
                                                budget, frozenset(direct)), tuple(linked), result)
    return Catalog(MappingProxyType(modules), tuple(entries[key] for key in sorted(entries)), exports)
