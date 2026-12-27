"""Trusted contracts and wiring for the dispatch system."""
from dataclasses import dataclass
from types import MappingProxyType

MAX_U24 = 0xFFFFFF


class Rejected(ValueError):
    def __init__(self, code, region=None):
        self.code = code
        self.region = region
        super().__init__(code if region is None else f"{code}: {region}")


@dataclass(frozen=True)
class Port:
    name: str
    minimum: int = 0
    maximum: int = MAX_U24

    def check(self, value):
        if type(value) is not int or not self.minimum <= value <= self.maximum:
            raise Rejected("input_range", self.name)


@dataclass(frozen=True)
class Contract:
    inputs: tuple[Port, Port]
    output: Port
    abi: str = "b016a-u24le-v1"
    effects: tuple[str, ...] = ("stdin", "stdout", "exit")


BOXES = Port("cajas")
PACK = Contract((Port("unidades"), Port("capacidad", 1, 65535)), BOXES)
RATE = Contract((BOXES, Port("centavos_por_caja", 0, 65535)), Port("total_centavos"))
EXPECTED = MappingProxyType({"embalaje": PACK, "tarifa": RATE})


def check_link(contracts):
    if set(contracts) != set(EXPECTED):
        raise Rejected("incomplete_release")
    packed, tariff = contracts["embalaje"], contracts["tarifa"]
    if packed.abi != tariff.abi or packed.output != tariff.inputs[0]:
        raise Rejected("incompatible_link", "tarifa")
