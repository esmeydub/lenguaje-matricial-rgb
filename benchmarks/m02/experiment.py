"""Shared definitions, an independent flat DAG, and the reuse experiment."""
import json
from dataclasses import fields, is_dataclass
from enum import Enum

from .execute import execute
from .model import (
    MAX_U24, Add, Call, Contract, Datum, Definition, Less, Permission, Port, Read, Right, Type,
)
from .validate import Plan

APP = ("app",)
SEED = APP + ("seed",)
STEP = APP + ("step",)
BIAS = STEP + ("bias",)
READ_SEED = Permission(Right.READ, SEED)
READ_BIAS = Permission(Right.READ, BIAS)
INVOKE_STEP = Permission(Right.INVOKE, STEP)
GRANTS = frozenset((Permission(Right.INVOKE, APP), INVOKE_STEP, READ_SEED, READ_BIAS))
U24, BOOL = Type.U24, Type.BOOL


def fixture():
    sub = Definition(
        STEP, Contract((U24,), (U24,), frozenset((BIAS,)), frozenset((READ_BIAS,)),
                       2, frozenset((BIAS,))),
        (Read(BIAS), Add(Port(0), Port(0, 0))), (Port(0, 1),),
    )
    app = Definition(
        APP, Contract((U24, U24), (U24, BOOL), frozenset((SEED, BIAS)),
                      frozenset((READ_SEED, INVOKE_STEP, READ_BIAS)),
                      9, frozenset((SEED, STEP))),
        (Read(SEED), Call(STEP, (Port(0),), sub.contract.permissions),
         Call(STEP, (Port(0, 0),), sub.contract.permissions),
         Add(Port(0, 1), Port(0, 2)), Less(Port(0, 3), Port(1))),
        (Port(0, 3), Port(0, 4)),
    )
    return (app, sub, Datum(SEED, U24, 7), Datum(BIAS, U24, 1))


def reference(args, fuel):
    """Flat, content-specific DAG. Slots 0 and 1 are the external inputs."""
    graph = (
        ("read", SEED, 7), ("enter",), ("read", BIAS, 1), ("add", 0, 3),
        ("enter",), ("read", BIAS, 1), ("add", 2, 5), ("add", 4, 6), ("lt", 7, 1),
    )
    slots, reads = list(args), []
    for opcode, *operands in graph:
        if fuel == 0:
            return None, "fuel", fuel, tuple(reads)
        fuel -= 1
        if opcode == "enter":
            continue
        left, right = operands
        if opcode == "read":
            reads.append(left)
            slots.append(right)
        elif opcode == "add":
            result = slots[left] + slots[right]
            if result > MAX_U24:
                return None, "overflow", fuel, tuple(reads)
            slots.append(result)
        else:
            slots.append(slots[left] < slots[right])
    return tuple(slots[-2:]), None, fuel, tuple(reads)


def byte_size(obj):
    return len(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8"))


def representation(entries, instances, indexed):
    """Instrument sizes using a shared JSON envelope for both reference schemes."""
    paths = sorted(entry.id for entry in entries)
    indices = {path: index for index, path in enumerate(paths)}
    symbols = ["/".join(path) for path in paths] if indexed else []

    def project(value):
        if isinstance(value, Enum):
            return value.value
        if isinstance(value, frozenset):
            return sorted((project(item) for item in value), key=lambda item: json.dumps(item, sort_keys=True))
        if isinstance(value, tuple):
            if value and all(isinstance(item, str) for item in value):
                return indices[value] if indexed else "/".join(value)
            return [project(item) for item in value]
        if is_dataclass(value):
            return {"kind": type(value).__name__, **{
                field.name: project(getattr(value, field.name)) for field in fields(value)
            }}
        return value

    directory, contracts, bodies = [], [], []
    for entry in sorted(entries, key=lambda item: item.id):
        directory.append([project(entry.id), type(entry).__name__])
        if isinstance(entry, Definition):
            contracts.append(project(entry.contract))
            bodies.append([project(entry.steps), project(entry.outputs)])
        else:
            bodies.append([project(entry.type), entry.value])
    applications = [[project(APP), list(args)] for args in instances]
    payload = dict(version=1, symbols=symbols, directory=directory, contracts=contracts,
                   bodies=bodies, applications=applications)
    return (byte_size(symbols) + byte_size(directory), byte_size(contracts),
            byte_size(bodies), byte_size(applications), byte_size(payload))


def compare_one(plan, args, fuel):
    got = execute(plan, APP, args, GRANTS, fuel)
    assert (got.values, got.error, got.remaining, got.reads) == reference(args, fuel)


def benchmark():
    entries = fixture()
    plan = Plan(entries)
    definitions = sum(isinstance(entry, Definition) for entry in entries)
    print("instances,profile,definitions,directory_bytes,contract_bytes,body_data_bytes,application_bytes,total_bytes")
    for count in (1, 10, 100, 1000):
        instances = tuple((i, i * 2 + 5) for i in range(count))
        for args in instances:
            compare_one(plan, args, 9)
        for indexed in (False, True):
            profile = "indexed" if indexed else "symbolic"
            sizes = representation(entries, instances, indexed)
            print(count, profile, definitions, *sizes, sep=",")
    print("M02_REUSE: PASS applications=1111")
