"""Immutable inputs to the M02 composition validator."""
from dataclasses import dataclass
from enum import Enum

MAX_U24 = 0xFFFFFF
MAX_BUDGET = 1_000_000
MAX_REGIONS = 2048
MAX_STEPS = 1024
MAX_TOTAL_STEPS = 16384
MAX_PORTS = 16
MAX_DEPTH = 16

RegionId = tuple[str, ...]


class Type(Enum):
    U24 = "u24"
    BOOL = "bool"


class Right(Enum):
    INVOKE = "invoke"
    READ = "read"


@dataclass(frozen=True)
class Permission:
    right: Right
    region: RegionId


@dataclass(frozen=True)
class Port:
    index: int
    step: int | None = None


@dataclass(frozen=True)
class Literal:
    type: Type
    value: int | bool


@dataclass(frozen=True)
class Add:
    left: Port
    right: Port


@dataclass(frozen=True)
class Less:
    left: Port
    right: Port


@dataclass(frozen=True)
class Read:
    region: RegionId


@dataclass(frozen=True)
class Call:
    region: RegionId
    args: tuple[Port, ...]
    delegate: frozenset[Permission]


@dataclass(frozen=True)
class Contract:
    inputs: tuple[Type, ...]
    outputs: tuple[Type, ...]
    reads: frozenset[RegionId]
    permissions: frozenset[Permission]
    budget: int
    dependencies: frozenset[RegionId]


@dataclass(frozen=True)
class Definition:
    id: RegionId
    contract: Contract
    steps: tuple[Literal | Add | Less | Read | Call, ...]
    outputs: tuple[Port, ...]


@dataclass(frozen=True)
class Datum:
    id: RegionId
    type: Type
    value: int | bool


class Rejected(ValueError):
    def __init__(self, code, region=None, step=None):
        self.code = code
        self.region = region
        self.step = step
        super().__init__(f"{code} region={region!r} step={step!r}")


def ensure(condition, code, region=None, step=None):
    if not condition:
        raise Rejected(code, region, step)


def valid_value(kind, value):
    if kind is Type.BOOL:
        return type(value) is bool
    return kind is Type.U24 and type(value) is int and 0 <= value <= MAX_U24
