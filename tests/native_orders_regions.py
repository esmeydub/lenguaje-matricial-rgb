"""End-to-end SDK regional editing, audited ELF, and persistent orders."""
import argparse
import copy
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, unpack
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "sdk"), str(ROOT / "engine/admin_native")]
from mrg_sdk.native_regions import source_rows
from quote import load_native_orders
from m02.model import Rejected as RegionRejected
from package import load
from service import Admin
from state import ENTRY, GRANTS, Session
from store import Rejected, Store

EXAMPLE = ROOT / "examples/mrg_admin_native"
ADMIN = ROOT / "examples/mrg_admin/sistema.mrg"
BASE = EXAMPLE / "base.mrg"
MAP = EXAMPLE / "regiones.json"
PATCH = EXAMPLE / "descuento.json"


def sdk(work, *args):
    return subprocess.run([ROOT / "sdk/mrg", *args], cwd=work, capture_output=True, text=True, timeout=180)


def build(work):
    proposal = json.loads(PATCH.read_text())
    found = sdk(work, "regions", BASE, MAP)
    assert found.returncode == 0, found.stderr
    directory = json.loads(found.stdout)
    assert directory["entry"] == "pedidos/cotizacion"
    assert directory["revision"] == proposal["revision"]
    assert [(r["name"], r["editable_expression"]) for r in directory["regions"]] == [
        ("pedidos/descuento", True), ("pedidos/cotizacion", False),
    ]

    def run(proposal_path, target="pedidos/descuento", output="built"):
        return sdk(work, "region-build", BASE, MAP, proposal_path, output, "--allow", target)

    candidates = (
        ("pedidos/cotizacion", "región fuera", {"region": "pedidos/descuento"}),
        ("pedidos/cotizacion", "expresión escalar", {"region": "pedidos/cotizacion"}),
        ("pedidos/descuento", "revisión obsoleta", {"revision": "0" * 64}),
        ("pedidos/descuento", "paso 1", {"steps": [{"id": "x", "op": "call", "args": []}]}),
        ("pedidos/descuento", "referencia desconocida", {"steps": [
            {"id": "x", "op": "add", "args": ["futuro", "primero"]}]}),
        ("pedidos/descuento", "se esperaba u24", {"result": "debajo"}),
    )
    for target, diagnostic, changes in candidates:
        invalid = copy.deepcopy(proposal)
        invalid.update(changes)
        path = work / "invalid.json"
        path.write_text(json.dumps(invalid))
        rejected = run(path, target)
        assert rejected.returncode != 0 and diagnostic in rejected.stderr, rejected
        assert not (work / "built").exists()

    result = run(PATCH)
    assert result.returncode == 0, result.stderr
    outcome = json.loads(result.stdout)
    edited, elf = Path(outcome["source"]), Path(outcome["elf"])
    source, native = edited.read_bytes(), elf.read_bytes()
    assert outcome["region"] == "pedidos/descuento" and outcome["revision"] == sha256(source).hexdigest()
    assert "MRG_CPU: PASS" in outcome["compiler"]
    before, after = source_rows(BASE.read_bytes()), source_rows(source)
    assert before[0] != after[0] and before[1:] == after[1:]
    assert source == (EXAMPLE / "compilado/programa.mrg").read_bytes()
    assert native == (EXAMPLE / "compilado/programa.elf").read_bytes()
    rejected = run(PATCH)
    assert rejected.returncode != 0 and edited.read_bytes() == source and elf.read_bytes() == native
    return elf


def native_vectors(elf):
    for subtotal in (0, 1, 9998, 9999, 10000, 10001, 10009, 10010, 0xfffffe, 0xffffff):
        expected = subtotal if subtotal < 10000 else subtotal - subtotal // 10
        result = subprocess.check_output([elf], input=pack("<III", subtotal, 0, 20), env={}, timeout=3)
        assert unpack("<II", result) == (expected, 0), (subtotal, result)
    for frame, status in ((pack("<III", 10000, 0, 0), 4), (pack("<III", 0x1000000, 0, 20), 3)):
        assert unpack("<II", subprocess.check_output([elf], input=frame, timeout=3)) == (0, status)
    print("MRG_NATIVE_ORDERS_ELF: PASS boundaries=10 fuel=1 range=1")


def orders(work, elf, graphics):
    original = load(ADMIN)
    package = load_native_orders(ADMIN, elf)
    path = work / "pedidos.sqlite"
    store = Store(path)
    try:
        previous = Admin(original, store).create("Pedido anterior", "5000", "5000")
        assert previous.total == 10039
    finally:
        store.close()

    store = Store(path)
    try:
        orders = Admin(package, store)
        below = orders.create("Sin rebaja", "4960", "5000")
        assert below.total == 9999
        if graphics:
            from window import AdminWindow, Gtk
            assert Gtk.init_check()[0]
            window = AdminWindow(package, store)
            window.window.show_all()
            try:
                window.navigation[3].emit("clicked")
                for field, value in zip(window.fields, ("Con rebaja", "4961", "5000"), strict=True):
                    field.set_text(value)
                window.create_button.emit("clicked")
                assert "9.000 centavos" in window.feedback.get_text(), window.feedback.get_text()
                window.advance.emit("clicked")
                assert store.list()[0].status == 1
            finally:
                window.window.destroy()
        else:
            assert orders.create("Con rebaja", "4961", "5000").total == 9000

        try:
            package.ui.system.run(ENTRY, (4961, 5000), frozenset(), 20)
        except RegionRejected as error:
            assert error.code == "entry_authority"
        else:
            raise AssertionError("la capa nativa omitió la autoridad F12")
        assert package.ui.system.run(ENTRY, (0xffffff, 1), GRANTS, 20).error == "overflow"
        bad = load_native_orders(ADMIN, work / "missing.elf")
        try:
            Admin(bad, store).create("Nativo fallido", "4961", "5000")
        except Rejected:
            pass
        else:
            raise AssertionError("se registró un pedido sin cotización válida")
        assert [(order.customer, order.total) for order in store.list()] == [
            ("Con rebaja", 9000), ("Sin rebaja", 9999), ("Pedido anterior", 10039),
        ]
        assert store.movements(previous.id)[0].status == previous.status
        assert Session(package.ui).calculate("4961", "5000").total == 9000
    finally:
        store.close()
    print(f"MRG_NATIVE_ORDERS: PASS subtotal=10000 total=9000 historial=1 gtk={int(graphics)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--gtk", action="store_true")
    args = parser.parse_args()
    with TemporaryDirectory(prefix="mrg-native-orders-test-") as directory:
        work = Path(directory)
        elf = build(work)
        native_vectors(elf)
        orders(work, elf, args.gtk)
