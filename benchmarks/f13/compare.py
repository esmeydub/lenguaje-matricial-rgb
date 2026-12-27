"""Paired authoring evidence and optional matched external-provider campaign."""
import argparse
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
from random import Random
from statistics import median
import sys
from time import perf_counter_ns

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "engine/component_authoring"))
from authoring import assemble, load_task, read, schema
from link import path
from m02.model import Permission, Right
from m04.provider import external

EXAMPLES = ROOT / "examples/mrg_component_authoring"
BASE = ROOT / "examples/mrg_components/cotizador.json"
FEE = path("tarifas/cotizar/recargo")
MODES = ("structured", "textual")
TASKS = {
    "extra": ("Cotiza por separado primero y segundo. Suma ambos importes y agrega extra.", 2),
    "limite": ("Cotiza por separado primero y segundo. Devuelve si su suma es estrictamente menor que tope.", 2),
    "detalle": ("Cotiza base una vez. Devuelve el importe cotizado y si quedó estrictamente debajo de tope.", 1),
    "actualizar": ("Mantén la cotización de primero y segundo. Suma ambos importes y agrega 5 al total.", 2),
}
MAX = 0xffffff


def answer(name, values, fee):
    if name == "detalle":
        total = values[0] + fee
        return (total, total < values[1])
    total = values[0] + values[1] + 2 * fee
    if name == "limite":
        return (total < values[2],)
    return (total + (values[2] if name == "extra" else 5),)


def verify(name, task, system):
    entry = path(task.entry)
    grants = frozenset((Permission(Right.INVOKE, entry),
                        Permission(Right.INVOKE, path("tarifas/cotizar")),
                        Permission(Right.INVOKE, path("tarifas/cotizar/aplicar")),
                        Permission(Right.READ, FEE)))
    rng = Random(130017)
    width = len(task.args)
    vectors = [(0,) * width, (MAX,) * width, (MAX - 6,) + (0,) * (width - 1)]
    vectors += [tuple(rng.randrange(1000) for _ in range(width)) for _ in range(29)]
    count = 0
    for fee in (7, 19):
        if fee != 7:
            snapshot = system.read()
            system.update_resource(snapshot, snapshot.token(FEE), fee, frozenset((FEE,)))
        for values in vectors:
            expected = answer(name, values, fee)
            overflow = values[0] + fee > MAX or (name != "detalle" and
                       (values[0] + values[1] + 2 * fee > MAX or
                        any(type(output) is int and output > MAX for output in expected)))
            got = system.run(entry, values, grants, task.budget)
            if overflow:
                if got.error != "overflow" or got.values is not None:
                    return count, "functional_output"
            elif (got.error is not None or got.values != expected
                  or tuple(type(v) for v in got.values) != tuple(type(v) for v in expected)
                  or got.reads != (FEE,) * TASKS[name][1]):
                return count, "functional_output"
            count += 1
    return count, None


def assess(raw, mode, name, task, base):
    before = perf_counter_ns()
    candidate, system, diagnostic, edits = assemble(raw, mode, task, base, repair=True)
    elapsed = perf_counter_ns() - before
    tests, failure = verify(name, task, system) if system else (0, None)
    if failure:
        diagnostic = dict(stage="functional", code=failure, component=task.entry, location=None)
    elif diagnostic:
        diagnostic = asdict(diagnostic)
    blob = json.dumps(candidate, sort_keys=True, separators=(",", ":")).encode() if candidate else None
    return dict(accepted=diagnostic is None, diagnostic=diagnostic, repairs=edits, vectors=tests,
                bytes=len(raw.encode()), constructor_ns=elapsed,
                catalog_sha256=sha256(blob).hexdigest() if blob else None)


def messages(name, task, mode):
    common = f"""Programa el componente {task.entry}. Entradas {task.args}, tipos {task.inputs},
salidas {task.outputs}, presupuesto {task.budget}. {TASKS[name][0]}
El único alias es importe(x) y aplica la tarifa vigente del catálogo. Las sumas son U24 comprobadas.
Usa referencias a resultados previos y conserva los permisos. Entrega solo la propuesta del componente."""
    if mode == "structured":
        info = ("Devuelve un objeto JSON con steps y result. Los pasos tienen id, op, y args, target o value "
                "según la operación. Usa call con target importe, add, less y literal.")
    else:
        info = ("Devuelve solo una función Python con el nombre y los parámetros indicados. Se permiten "
                "asignaciones simples, llamadas a importe, literales, suma, comparación <, return y tupla de retorno.")
    return [dict(role="system", content=info), dict(role="user", content=common)]


def paired(provider=None, model=None):
    base = read(BASE)
    rows = []
    for index, name in enumerate(TASKS):
        folder = EXAMPLES / name
        task = load_task(folder / "task.json")
        modes = MODES if index % 2 == 0 else tuple(reversed(MODES))
        for mode in modes:
            history = messages(name, task, mode)
            tries = []
            for i in range(2 if provider else 1):
                if provider:
                    req = dict(model=model, seed=130017 + index, temperature=0, max_output_tokens=1024,
                               response_schema=schema(task) if mode == "structured" else None, messages=history)
                    reply = external(provider, req)
                    raw = reply.text
                    metrics = {k: v for k, v in asdict(reply).items() if k != "text"}
                else:
                    raw = (folder / ("structured.json" if mode == "structured" else "textual.py")).read_text()
                    metrics = dict(input_tokens=None, output_tokens=None, model_ms=None, cost_usd=None)
                attempt = dict(**assess(raw, mode, name, task, base), **metrics, text=raw)
                tries.append(attempt)
                if attempt["accepted"]:
                    break
                history.extend([dict(role="assistant", content=raw),
                                dict(role="user", content="Corrige la propuesta con este diagnóstico: " +
                                     json.dumps(attempt["diagnostic"], ensure_ascii=False))])
            rows.append(dict(task=name, mode=mode, attempts=tries))
    summary = {}
    for mode in MODES:
        cases = [r["attempts"] for r in rows if r["mode"] == mode]
        summary[mode] = dict(tasks=len(cases), first_pass=sum(c[0]["accepted"] for c in cases),
                             final_pass=sum(c[-1]["accepted"] for c in cases),
                             attempts=sum(map(len, cases)), proposal_bytes=sum(x["bytes"] for c in cases for x in c),
                             median_constructor_ns=median(x["constructor_ns"] for c in cases for x in c),
                             vectors=sum(c[-1]["vectors"] for c in cases))
    return dict(author=model if provider else "Codex, autoría directa archivada", provider=bool(provider),
                summary=summary, campaigns=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--provider")
    parser.add_argument("--model")
    parser.add_argument("--record", type=Path)
    args = parser.parse_args()
    if bool(args.provider) != bool(args.model):
        parser.error("--provider and --model must be supplied together")
    report = paired(args.provider, args.model)
    if args.record:
        with args.record.open("x", encoding="utf-8") as stream:
            json.dump(report, stream, ensure_ascii=False, indent=2, sort_keys=True)
            stream.write("\n")
    print(json.dumps(report["summary"], sort_keys=True))
    return int(any(v["final_pass"] < v["tasks"] for v in report["summary"].values()))


if __name__ == "__main__":
    sys.exit(main())
