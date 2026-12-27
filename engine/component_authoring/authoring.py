"""Two authoring frontends for a host-scoped F12 component."""
import ast
from copy import deepcopy
from dataclasses import dataclass
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "engine/components"), str(ROOT / "benchmarks")]

from link import link, path, read
from m02.model import Rejected
from system import System

MAX_BYTES = 16384
MAX_NODES = 64
IDENT = r"[A-Za-z_][A-Za-z0-9_]{0,31}"


@dataclass(frozen=True)
class Task:
    entry: str
    args: tuple
    inputs: tuple
    outputs: tuple
    budget: int
    aliases: tuple
    resources: tuple
    edit: bool


@dataclass(frozen=True)
class Diagnostic:
    stage: str
    code: str
    component: str
    location: str | int | None = None


class Invalid(ValueError):
    def __init__(self, stage, code, location=None):
        self.stage, self.code, self.location = stage, code, location
        super().__init__(code)


def require(b, code, location=None):
    if not b:
        raise Invalid("authoring", code, location)


def load_task(file):
    obj = read(file)
    require(type(obj) is dict and set(obj) == {"entry", "args", "inputs", "outputs", "budget", "aliases",
                                               "resources", "edit"}, "task_fields")
    key = path(obj["entry"])
    require(len(key) == 2, "task_entry")
    for field in ("args", "inputs", "outputs", "aliases", "resources"):
        require(type(obj[field]) is list and len(obj[field]) <= 16 and all(type(x) is str for x in obj[field]),
                "task_fields", field)
    require(len(obj["args"]) == len(obj["inputs"]) and len(set(obj["args"])) == len(obj["args"])
            and all(re.fullmatch(IDENT, arg) for arg in (*obj["args"], *obj["aliases"])), "task_args")
    require(type(obj["budget"]) is int and 0 <= obj["budget"] <= 1_000_000 and type(obj["edit"]) is bool,
            "task_contract")
    return Task(obj["entry"], *(tuple(obj[k]) for k in ("args", "inputs", "outputs")),
                obj["budget"], tuple(obj["aliases"]), tuple(obj["resources"]), obj["edit"])


def schema(task):
    ref = {"type": "string", "pattern": f"^{IDENT}$"}
    pair = {"type": "array", "items": ref, "minItems": 2, "maxItems": 2}

    def operation(name, fields):
        properties = {"id": ref, "op": {"const": name}, **fields}
        return {"type": "object", "properties": properties, "required": list(properties),
                "additionalProperties": False}

    forms = [operation(name, {"args": pair}) for name in ("add", "less")]
    forms.append(operation("literal", {"value": {"oneOf": [{"type": "integer", "minimum": 0, "maximum": 0xffffff},
                                                          {"type": "boolean"}]}}))
    if task.aliases:
        forms.append(operation("call", {"target": {"enum": list(task.aliases)},
                                        "args": {"type": "array", "items": ref, "maxItems": 16}}))
    if task.resources:
        forms.append(operation("read", {"target": {"enum": list(task.resources)}}))
    count = len(task.outputs)
    return {"type": "object", "additionalProperties": False, "required": ["steps", "result"],
            "properties": {"steps": {"type": "array", "maxItems": MAX_NODES, "items": {"oneOf": forms}},
                           "result": {"type": "array", "items": ref, "minItems": count, "maxItems": count}}}


class Body:
    def __init__(self, task):
        self.task = task
        self.steps = []
        self.labels = []
        self.references = {arg: [None, i] for i, arg in enumerate(task.args)}

    def ref(self, name, location):
        require(isinstance(name, str) and name in self.references, "unknown_reference", location)
        return self.references[name]

    def bind(self, name, value, location):
        require(type(name) is str and re.fullmatch(IDENT, name), "node_id", location)
        require(name not in self.references, "duplicate_node", location)
        self.references[name] = value

    def add(self, row, location):
        require(len(self.steps) < MAX_NODES, "node_limit", location)
        result = [len(self.steps), 0]
        self.steps.append(row)
        self.labels.append(location)
        return result

    def call(self, target, args, location):
        require(type(target) is str and target in self.task.aliases, "call_not_allowed", location)
        return self.add(["call", "@" + target, args], location)

    def read(self, target, location):
        require(type(target) is str and target in self.task.resources, "read_not_allowed", location)
        return self.add(["read", target], location)

    def literal(self, value, location):
        require(type(value) is bool or type(value) is int and 0 <= value <= 0xffffff,
                "literal_type", location)
        return self.add(["literal", "bool" if type(value) is bool else "u24", value], location)


def unique(pairs):
    result = {}
    for k, v in pairs:
        require(k not in result, "duplicate_key", k)
        result[k] = v
    return result


def structured(raw, task):
    try:
        obj = json.loads(raw, object_pairs_hook=unique)
    except json.JSONDecodeError as error:
        raise Invalid("syntax", "invalid_json", error.lineno) from None
    except Invalid:
        raise
    except ValueError:
        raise Invalid("syntax", "invalid_json_number") from None
    require(type(obj) is dict and set(obj) == {"steps", "result"}, "proposal_fields")
    require(type(obj["steps"]) is list and len(obj["steps"]) <= MAX_NODES, "node_limit")
    body = Body(task)
    extras = {"literal": {"value"}, "add": {"args"}, "less": {"args"},
              "read": {"target"}, "call": {"target", "args"}}
    for step in obj["steps"]:
        require(type(step) is dict, "node_fields")
        label, op = step.get("id"), step.get("op")
        require(type(label) is str and type(op) is str and op in extras, "operation")
        require(set(step) == ({"id", "op"} | extras[op]), "node_fields", label)
        if op in ("call", "add", "less"):
            args = step["args"]
            require(type(args) is list and len(args) <= 16, "arguments", label)
            refs = [body.ref(value, label) for value in args]
        if op == "call":
            value = body.call(step["target"], refs, label)
        elif op == "read":
            value = body.read(step["target"], label)
        elif op == "literal":
            value = body.literal(step["value"], label)
        else:
            require(len(refs) == 2, "arguments", label)
            value = body.add([op, *refs], label)
        body.bind(label, value, label)
    result = obj["result"]
    require(type(result) is list and len(result) == len(task.outputs), "result_signature")
    return body, [body.ref(name, "result") for name in result]


def textual(raw, task):
    try:
        tree = ast.parse(raw, mode="exec")
    except SyntaxError as error:
        raise Invalid("syntax", "invalid_python", error.lineno) from None
    require(sum(1 for _ in ast.walk(tree)) <= 512, "text_size")
    require(len(tree.body) == 1 and type(tree.body[0]) is ast.FunctionDef, "text_function")
    fn = tree.body[0]
    args = fn.args
    require(fn.name == task.entry.split("/")[-1] and not fn.decorator_list and fn.returns is None
            and not (args.posonlyargs or args.vararg or args.kwonlyargs or args.kwarg or args.defaults)
            and all(arg.annotation is None for arg in args.args) and tuple(a.arg for a in args.args) == task.args,
            "text_signature", fn.lineno)
    body = Body(task)

    def lower(expr):
        line = expr.lineno
        if type(expr) is ast.Name:
            return body.ref(expr.id, line)
        if type(expr) is ast.Constant:
            return body.literal(expr.value, line)
        if type(expr) is ast.BinOp and type(expr.op) is ast.Add:
            return body.add(["add", lower(expr.left), lower(expr.right)], line)
        if type(expr) is ast.Compare and len(expr.ops) == 1 and type(expr.ops[0]) is ast.Lt:
            return body.add(["less", lower(expr.left), lower(expr.comparators[0])], line)
        if type(expr) is ast.Call and type(expr.func) is ast.Name and not expr.keywords:
            if expr.func.id == "resource":
                require(len(expr.args) == 1 and type(expr.args[0]) is ast.Constant, "read_arguments", line)
                return body.read(expr.args[0].value, line)
            require(expr.func.id in task.aliases, "call_not_allowed", line)
            return body.call(expr.func.id, [lower(item) for item in expr.args], line)
        raise Invalid("authoring", "text_expression", line)

    require(type(fn.body[-1]) is ast.Return and fn.body[-1].value is not None, "missing_return", fn.lineno)
    for stmt in fn.body[:-1]:
        require(type(stmt) is ast.Assign and len(stmt.targets) == 1 and type(stmt.targets[0]) is ast.Name,
                "text_statement", stmt.lineno)
        body.bind(stmt.targets[0].id, lower(stmt.value), stmt.lineno)
    value = fn.body[-1].value
    result = value.elts if type(value) is ast.Tuple else (value,)
    require(len(result) == len(task.outputs), "result_signature", value.lineno)
    return body, list(map(lower, result))


def assemble(raw, mode, task, base, repair=False):
    labels = []
    edits = []
    try:
        require(mode in ("structured", "textual"), "proposal_mode")
        require(type(raw) is str and len(raw.encode()) <= MAX_BYTES, "proposal_size")
        if repair:
            fence = re.fullmatch(r"\s*```(?:json|python)?[^\S\n]*\n(.*?)\n```\s*", raw, re.S)
            if fence:
                raw = fence[1]
                edits.append("remove_single_fence")
        body, result = (structured if mode == "structured" else textual)(raw, task)
        labels = body.labels
        original = System(link(base))
        candidate = deepcopy(base)
        module_name, component = path(task.entry)
        module = next((m for m in candidate["modules"] if m["name"] == module_name), None)
        require(module is not None, "missing_module")
        require(set(task.aliases) <= module["imports"].keys(), "task_imports")
        entries = module["components"]
        index = next((i for i, item in enumerate(entries) if item["name"] == component), None)
        require(task.edit == (index is not None), "target_scope")
        item = dict(name=component, inputs=list(task.inputs), outputs=list(task.outputs),
                    budget=task.budget, body=body.steps, result=result)
        if task.edit:
            entries[index] = item
        else:
            entries.append(item)
            module["exports"].append(component)
        system = System(link(candidate))
        if task.edit:
            old = original.read()
            key = path(task.entry)
            original.update_component(old, old.token(key), system, frozenset((key,)))
            system = original
        return candidate, system, None, edits
    except Rejected as error:
        loc = error.step
        if error.region == path(task.entry) and type(loc) is int and 0 <= loc < len(labels):
            loc = labels[loc]
        component = "/".join(error.region) if error.region else task.entry
        return None, None, Diagnostic("link", error.code, component, loc), edits
    except Invalid as error:
        return None, None, Diagnostic(error.stage, error.code, task.entry, error.location), edits
    except (RecursionError, OverflowError, UnicodeError):
        return None, None, Diagnostic("syntax", "proposal_depth_or_encoding", task.entry), edits
