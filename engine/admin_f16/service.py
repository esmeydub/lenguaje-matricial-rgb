"""F16 application boundary: MRG calculates totals and authorizes transitions."""
from package import Package
from m02.model import Definition, Permission, Right, Type
from state import FormError, Session
from store import CANCELLED, COMPLETED, Rejected, STATES

NEXT = ("administracion", "siguiente")
CANCEL = ("administracion", "cancelable")


class Admin:
    def __init__(self, package: Package, store):
        self.quote = Session(package.ui)
        self.rules = package.rules
        self.store = store
        for key, outputs in ((NEXT, (Type.U24,)), (CANCEL, (Type.BOOL,))):
            entry = self.rules.read().regions.get(key)
            if (not isinstance(entry, Definition) or key not in self.rules.catalog.exports or
                    entry.contract.inputs != (Type.U24,) or entry.contract.outputs != outputs or
                    entry.contract.permissions or entry.contract.budget > 2):
                raise Rejected("Contrato MRG de estado incompatible.")

    def create(self, customer, first, second):
        customer = customer.strip()
        if not customer or len(customer) > 80 or not customer.isprintable():
            raise Rejected("Ingresa un cliente de 1 a 80 caracteres imprimibles.")
        try:
            quote = self.quote.calculate(first, second)
        except FormError as error:
            raise Rejected(error.message) from error
        return self.store.create(customer, quote.first, quote.second, quote.total)

    def change(self, order_id, generation, action):
        if action not in ("advance", "cancel"):
            raise Rejected("Acción desconocida.")

        def select(status):
            key = NEXT if action == "advance" else CANCEL
            result = self.rules.run(key, (status,), frozenset((Permission(Right.INVOKE, key),)), 2)
            if result.error:
                raise Rejected("No se pudo evaluar la transición MRG.")
            computed, = result.values
            if action == "cancel" and computed is True and status < COMPLETED:
                return CANCELLED
            if action == "advance" and status < COMPLETED and computed == status + 1 and computed < len(STATES):
                return computed
            raise Rejected("La transición no está permitida para este estado.")

        return self.store.transition(order_id, generation, select)
