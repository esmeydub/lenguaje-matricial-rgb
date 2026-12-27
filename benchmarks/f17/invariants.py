"""Bounded checks of two explicitly stated MRG invariants."""
from itertools import product
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "engine/admin_f16"))
from package import load
from service import Admin
from store import CANCELLED, COMPLETED, CONFIRMED, PENDING, Rejected, Store


def repeat_reference(n, fuel, indexed):
    """Charge the four operations of every read-only iteration in order."""
    for _ in range(n):
        for step in range(4):
            if fuel == 0:
                return "fuel", None
            fuel -= 1
            if step == 2 and not indexed:
                return "bounds", None
    return "ok", fuel


def repeat_formula(n, fuel, indexed):
    """Split payment before and after the only bounds check."""
    if fuel < 3:
        return "fuel", None
    if not indexed:
        return "bounds", None
    remaining = fuel - 3 - (1 + 4 * (n - 1))
    if remaining < 0:
        return "fuel", None
    return "ok", remaining


def repeats():
    cases = 0
    for n in (*range(2, 65), 4096):
        budgets = range(4 * n + 3) if n < 4096 else (
            0, 1, 2, 3, 4, 5, 4 * n - 2, 4 * n - 1, 4 * n, 4 * n + 1, 4 * n + 2, 1_000_000,
        )
        for fuel, indexed in product(budgets, (False, True)):
            assert repeat_reference(n, fuel, indexed) == repeat_formula(n, fuel, indexed)
            cases += 1
    return cases


TRANSITIONS = {
    (PENDING, "advance"): CONFIRMED,
    (PENDING, "cancel"): CANCELLED,
    (CONFIRMED, "advance"): COMPLETED,
    (CONFIRMED, "cancel"): CANCELLED,
}


def administration():
    package = load(ROOT / "examples/mrg_admin/sistema.mrg")
    checked = 0
    for sequence in product(("advance", "cancel", "obsolete"), repeat=4):
        repository = Store(":memory:")
        try:
            system = Admin(package, repository)
            order = system.create("Referencia", "100", "200")
            expected, generation = PENDING, 0
            trace = [PENDING]
            for action in sequence:
                actual_action = "advance" if action == "obsolete" else action
                supplied_generation = generation + 1 if action == "obsolete" else generation
                next_state = None if action == "obsolete" else TRANSITIONS.get((expected, action))
                try:
                    system.change(order.id, supplied_generation, actual_action)
                except Rejected:
                    assert next_state is None
                else:
                    assert next_state is not None
                    expected = next_state
                    trace.append(expected)
                    generation += 1
                current = repository.get(order.id)
                moves = repository.movements(order.id)
                assert (current.status, current.generation, current.total) == (expected, generation, 339)
                assert [m.status for m in moves] == trace
                assert [m.generation for m in moves] == list(range(generation + 1))
                assert [m.previous for m in moves] == [None, *trace[:-1]]
                checked += 1
        finally:
            repository.close()
    return checked


if __name__ == "__main__":
    print(f"F17_INVARIANTS: PASS readonly_loop_cases={repeats()} administration_steps={administration()}")
