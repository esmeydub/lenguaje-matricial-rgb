"""Matched public tasks and independent, held-out functional checks."""
from dataclasses import dataclass, replace
from random import Random

from m02.execute import execute
from m02.experiment import APP, GRANTS, SEED, BIAS, STEP, fixture
from m02.model import (
    MAX_U24, Add, Call, Contract, Definition, Less, Literal, Permission, Port, Read, Right, Type,
)

from .builder import Builder
from .schema import Diagnostic

ENTRY = ("main",)
U24, BOOL = Type.U24, Type.BOOL


@dataclass(frozen=True)
class Task:
    key: str
    prompt: str
    entries: tuple
    entry: tuple[str, ...]
    ceiling: dict
    grants: frozenset
    vectors: tuple
    oracle: object
    calls: int = 0

    def builder(self):
        return Builder(self.ceiling)


def pure(op, ret, value):
    contract = Contract((U24,), (ret,), frozenset(), frozenset(), 2, frozenset())
    body = (Literal(U24, value), op(Port(0), Port(0, 0)))
    return Definition(ENTRY, contract, body, (Port(0, 1),))


def tasks(seed):
    rng = Random(seed)
    values = tuple(dict.fromkeys((0, 1, 4, 8, 9, MAX_U24, MAX_U24 - 2,
                                  *(rng.randrange(MAX_U24 + 1) for _ in range(7)))))
    result = []
    for key, literal, operation, ret in (("arithmetic", 3, Add, U24),
                                        ("decision", 9, Less, BOOL),
                                        ("repair", 5, Add, U24)):
        entry = pure(operation, ret, literal)
        comparison = ret is BOOL

        def oracle(args, limit=literal, comparison=comparison):
            if comparison:
                return (args[0] < limit,), None, ()
            total = args[0] + limit
            return (None, "overflow", ()) if total > MAX_U24 else ((total,), None, ())

        instruction = (f"Construye main(U24) → Bool. Devuelve si la entrada es menor que {literal}."
                       if comparison else f"Construye main(U24) → U24. Suma {literal} con overflow verificable.")
        if key == "repair":
            instruction += " Repara la propuesta inicial si su envoltura o un puerto inequívoco están incompletos."
        result.append(Task(key, instruction + " Sin datos ni permisos; presupuesto 2.",
                           (entry,), ENTRY, {ENTRY: frozenset()},
                           frozenset((Permission(Right.INVOKE, ENTRY),)),
                           tuple((x,) for x in values), oracle))

    app, step, seed_region, bias = fixture()

    def composition_oracle(args):
        total = args[0] + 9
        if args[0] == MAX_U24:
            return None, "overflow", (SEED, BIAS)
        if total > MAX_U24:
            return None, "overflow", (SEED, BIAS, BIAS)
        return (total, total < args[1]), None, (SEED, BIAS, BIAS)

    ceiling = {app.id: app.contract.permissions, step.id: step.contract.permissions,
               seed_region.id: frozenset(), bias.id: frozenset()}
    public = ("Construye app(U24,U24) → (U24,Bool) con presupuesto 9. "
              "app/step(U24) → U24, presupuesto 2, suma su entrada y app/step/bias=1. "
              "app lee app/seed=7. Invoca app/step primero con la entrada 0 y luego con seed. "
              "Suma los dos resultados y devuelve esa suma y si es menor que la entrada 1. "
              "Declara las dependencias directas y efectos transitivos exactos. "
              "Delega solo read sobre app/step/bias en ambos sitios.")
    result.append(Task("composition", public, (app, step, seed_region, bias), APP, ceiling,
                       GRANTS, tuple((x, y) for x in values for y in (0, 9, 10, MAX_U24)),
                       composition_oracle, 2))

    # The requesting host approved only a read of seed. The definition may narrow
    # the original contract by dropping step and its authority in a new artifact.
    narrow = replace(app, contract=Contract((U24,), (U24,), frozenset((SEED,)),
                                            frozenset((Permission(Right.READ, SEED),)), 2, frozenset((SEED,))),
                     steps=(Read(SEED), Add(Port(0), Port(0, 0))), outputs=(Port(0, 1),))

    def narrow_oracle(args):
        value = args[0] + 7
        return (None, "overflow", (SEED,)) if value > MAX_U24 else ((value,), None, (SEED,))

    rights = narrow.contract.permissions
    result.append(Task("permission", "Construye la variante de menor autoridad de app. Firma app(U24) → U24, "
                       "presupuesto 2. Lee solo app/seed=7 y súmalo a la entrada. "
                       "Emite solamente app y app/seed. Elimina permisos para invocar step o leer bias.",
                       (narrow, seed_region), APP, {APP: rights, SEED: frozenset()},
                       rights | {Permission(Right.INVOKE, APP)}, tuple((x,) for x in values), narrow_oracle))
    return tuple(result)


def functional(task, artifact):
    if artifact.entry != task.entry or {r.id for r in artifact.regions} != set(task.ceiling):
        return Diagnostic("functional", "catalog_mismatch")
    entry = artifact.plan._region(artifact.entry)
    if sum(isinstance(step, Call) for step in entry.steps) != task.calls:
        return Diagnostic("functional", "composition_mismatch")
    expected_contract = next(region.contract for region in task.entries if region.id == task.entry)
    if entry.contract != expected_contract:
        return Diagnostic("functional", "contract_mismatch")
    for values in task.vectors:
        result = execute(artifact.plan, artifact.entry, values, task.grants, expected_contract.budget)
        if (result.values, result.error, result.reads) != task.oracle(values):
            return Diagnostic("functional", "held_out_failure")
    return None
