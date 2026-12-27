"""Validated form events and in-session history."""
from collections import deque
from dataclasses import dataclass
import re

from bundle import App
from m02.model import MAX_U24, Definition, Permission, Right, Type

ENTRY = ("pedidos", "total")
RATE = ("tarifas", "cotizar")
FEE = ("tarifas", "recargo")
GRANTS = frozenset((Permission(Right.INVOKE, ENTRY), Permission(Right.INVOKE, RATE),
                    Permission(Right.READ, FEE)))


@dataclass(frozen=True)
class Quote:
    sequence: int
    first: int
    second: int
    total: int


@dataclass(frozen=True)
class FormError(ValueError):
    message: str
    field: int | None = None


class Session:
    def __init__(self, app: App):
        definition = app.system.read().regions.get(ENTRY)
        if (not isinstance(definition, Definition) or ENTRY not in app.system.catalog.exports or
                definition.contract.inputs != (Type.U24, Type.U24) or
                definition.contract.outputs != (Type.U24,) or definition.contract.budget > 20 or
                not definition.contract.permissions <= GRANTS):
            raise ValueError("contrato de cotización incompatible")
        self.system = app.system
        self.history = deque(maxlen=1000)
        self.sequence = 0

    def calculate(self, first, second):
        values = []
        for i, value in enumerate((first, second)):
            if len(value) > 16 or not re.fullmatch(r"[0-9]{1,8}", value.strip()):
                raise FormError("Ingresa un entero entre 0 y 16.777.215.", i)
            amount = int(value)
            if amount > MAX_U24:
                raise FormError("El importe supera 16.777.215.", i)
            values.append(amount)
        outcome = self.system.run(ENTRY, tuple(values), GRANTS, 20)
        if outcome.error:
            message = "El total supera el límite U24." if outcome.error == "overflow" else "No se pudo calcular el total."
            raise FormError(message)
        self.sequence += 1
        quote = Quote(self.sequence, *values, outcome.values[0])
        self.history.appendleft(quote)
        return quote

    def bars(self):
        recent = list(self.history)[:5]
        maximum = max((item.total for item in recent), default=0) or 1
        return tuple((item, item.total / maximum) for item in recent)
