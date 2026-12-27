"""Wire profiles, bounded JSON decoding, and generation schemas."""
import json
from dataclasses import dataclass

from m02.model import MAX_BUDGET, MAX_PORTS, MAX_REGIONS, MAX_STEPS, MAX_U24

REGIONAL = "m04-region-v1"
SSA = "m04-ssa-v1"
PROFILES = (REGIONAL, SSA)
MAX_BYTES = 65_536
MAX_DEPTH = 16

OPS = {
    "literal": ("type", "value"),
    "add": ("left", "right"),
    "less": ("left", "right"),
    "read": ("region",),
    "call": ("region", "args", "delegate"),
}
CONTRACT = ("inputs", "outputs", "reads", "permissions", "budget", "dependencies")


@dataclass(frozen=True)
class Diagnostic:
    stage: str
    code: str
    region: str | None = None
    step: int | str | None = None
    field: str | None = None


class Invalid(ValueError):
    def __init__(self, diagnostic):
        self.diagnostic = diagnostic
        super().__init__(str(diagnostic))


def fail(code, *, stage="shape", region=None, step=None, field=None):
    raise Invalid(Diagnostic(stage, code, region, step, field))


def _unique(pairs):
    result = {}
    for name, value in pairs:
        if name in result:
            fail("duplicate_key", stage="syntax", field=name)
        result[name] = value
    return result


def _nonfinite(value):
    fail("nonfinite", stage="syntax", field=value)


def decode_json(raw):
    if not isinstance(raw, (str, bytes)):
        fail("payload_type", stage="syntax")
    try:
        if len(raw) > MAX_BYTES or isinstance(raw, str) and len(raw.encode("utf-8")) > MAX_BYTES:
            fail("payload_limit", stage="syntax")
        if isinstance(raw, bytes):
            raw = raw.decode("utf-8")
        document = json.loads(raw, object_pairs_hook=_unique, parse_constant=_nonfinite)
    except (UnicodeError, json.JSONDecodeError, RecursionError):
        fail("json", stage="syntax")
    except ValueError as error:
        if isinstance(error, Invalid):
            raise
        fail("json", stage="syntax")
    pending = [(document, 0)]
    while pending:
        value, depth = pending.pop()
        if depth > MAX_DEPTH:
            fail("nesting_limit", stage="syntax")
        if type(value) is dict:
            pending.extend((item, depth + 1) for item in value.values())
        elif type(value) is list:
            pending.extend((item, depth + 1) for item in value)
    return document


def canonical_json(value):
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":")).encode("utf-8")


def object_schema(properties):
    return dict(type="object", properties=properties, required=list(properties), additionalProperties=False)


def array(items, maximum, minimum=0):
    return dict(type="array", items=items, maxItems=maximum, minItems=minimum)


def integer(maximum):
    return dict(type="integer", minimum=0, maximum=maximum)


def schema(profile):
    if profile not in PROFILES:
        fail("profile", field="profile")
    name = dict(type="string", pattern=r"^[A-Za-z_][A-Za-z0-9_]{0,31}$")
    path = dict(type="string", pattern=r"^[A-Za-z_][A-Za-z0-9_]{0,31}(/[A-Za-z_][A-Za-z0-9_]{0,31}){0,3}$")
    kind = dict(enum=["u24", "bool"])
    value = dict(anyOf=[integer(MAX_U24), dict(type="boolean")])
    if profile == REGIONAL:
        ref = dict(anyOf=[
            object_schema(dict(arg=integer(MAX_PORTS - 1))),
            object_schema(dict(node=name, out=integer(MAX_PORTS - 1))),
        ])
    else:
        ref = dict(type="array", prefixItems=[
            dict(anyOf=[dict(type="null"), integer(MAX_STEPS - 1)]), integer(MAX_PORTS - 1),
        ], minItems=2, maxItems=2)
    permission = object_schema(dict(right=dict(enum=["read", "invoke"]), region=path))
    permissions = array(permission, 2 * MAX_REGIONS)
    args = array(ref, MAX_PORTS)
    op_fields = dict(type=kind, value=value, left=ref, right=ref, region=path, args=args, delegate=permissions)
    patterns = []
    for op, fields in OPS.items():
        attributes = dict(op=dict(const=op))
        if profile == REGIONAL:
            attributes["id"] = name
        attributes.update({field: op_fields[field] for field in fields})
        patterns.append(object_schema(attributes))
    contract = object_schema(dict(
        inputs=array(kind, MAX_PORTS), outputs=array(kind, MAX_PORTS),
        reads=array(path, MAX_REGIONS), permissions=permissions,
        budget=integer(MAX_BUDGET), dependencies=array(path, MAX_REGIONS),
    ))
    definition = object_schema(dict(
        kind=dict(const="definition"), id=path, contract=contract,
        steps=array(dict(anyOf=patterns), MAX_STEPS), outputs=args,
    ))
    data = object_schema(dict(kind=dict(const="data"), id=path, type=kind, value=value))
    return object_schema(dict(profile=dict(const=profile), entry=path,
                              regions=array(dict(anyOf=[definition, data]), MAX_REGIONS, 1)))
