"""Reference equivalence, local persistence and GTK tests for the F16 application."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory
from threading import Barrier

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "engine/admin_f16"))
from package import load
from service import Admin
from store import CANCELLED, COMPLETED, CONFIRMED, PENDING, Rejected, Store

SOURCE = ROOT / "examples/mrg_admin/sistema.mrg"


def rejects(action):
    try:
        action()
    except Rejected:
        return
    raise AssertionError("expected rejection")


def functional(package, work):
    db = work / "orders.sqlite"
    store = Store(db)
    admin = Admin(package, store)
    name = "O'Hara'); DROP TABLE orders;--"
    orders = []
    reference = []
    for i in range(32):
        customer = name if i == 0 else f"Cliente {i}"
        order = admin.create(customer, str(i * 10), str(i * 20))
        orders.append(order)
        total = i * 30 + 39
        status = i % 4
        if status == CONFIRMED or status == COMPLETED:
            current = admin.change(order.id, 0, "advance")
            if status == COMPLETED:
                admin.change(order.id, current.generation, "advance")
        elif status == CANCELLED:
            admin.change(order.id, 0, "cancel")
        reference.append((order.id, customer, i * 10, i * 20, total, status, 2 if status == COMPLETED else int(status != PENDING)))

    def observable(order):
        return order.id, order.customer, order.first, order.second, order.total, order.status, order.generation

    assert [observable(order) for order in store.list()] == list(reversed(reference))
    assert store.summary() == ((8, 8, 8, 8), sum(r[4] for r in reference if r[5] == COMPLETED))
    for status in range(4):
        assert [observable(order) for order in store.list(status)] == [r for r in reversed(reference) if r[5] == status]
    assert [x.id for x in store.list(limit=2, before=31)] == [30, 29]
    assert db.stat().st_mode & 0o777 == 0o600

    for customer, first, second in (("", "1", "2"), ("x\nxx", "1", "2"), ("x"*81, "1", "2"),
                                    ("X", "-1", "0"), ("X", "1.5", "1"), ("X", "16777216", "0"),
                                    ("X", "16777215", "0")):
        rejects(lambda: admin.create(customer, first, second))
    for action in ("advance", "cancel"):
        rejects(lambda: admin.change(orders[2].id, 2, action))
        rejects(lambda: admin.change(orders[3].id, 1, action))
    rejects(lambda: admin.change(orders[1].id, 0, "advance"))
    rejects(lambda: admin.change(orders[0].id, 0, "otro"))
    rejects(lambda: store.list("0 OR 1=1"))
    rejects(lambda: store.list(limit=201))
    rejects(lambda: store.list(before="1"))
    assert len(store.list()) == len(reference)

    # Simulate failure of the second statement of the transition.
    store.db.execute("CREATE TEMP TRIGGER failure BEFORE INSERT ON movements "
                     "BEGIN SELECT raise(ABORT,'test'); END")
    try:
        admin.change(orders[0].id, 0, "advance")
    except sqlite3.IntegrityError:
        pass
    else:
        raise AssertionError("expected write rollback")
    assert store.get(orders[0].id).status == PENDING and len(store.movements(orders[0].id)) == 1
    store.db.execute("DROP TRIGGER failure")
    store.close()

    arrived = Barrier(2)

    def compete(_):
        session = Store(db)
        try:
            other = Admin(package, session)
            arrived.wait()
            try:
                return other.change(orders[0].id, 0, "advance").status
            except Rejected:
                return "stale"
        finally:
            session.close()

    with ThreadPoolExecutor(2) as pool:
        assert set(pool.map(compete, (0, 1))) == {CONFIRMED, "stale"}
    with sqlite3.connect(work / "foreign.sqlite") as external:
        external.execute("CREATE TABLE preserved (x)")
    rejects(lambda: Store(work / "foreign.sqlite"))
    reopened = Store(db)
    try:
        assert reopened.get(orders[0].id).customer == name
        assert tuple(move.status for move in reopened.movements(orders[0].id)) == (PENDING, CONFIRMED)
        assert tuple(move.status for move in reopened.movements(orders[2].id)) == (PENDING, CONFIRMED, COMPLETED)
    finally:
        reopened.close()
    print("MRG_ADMIN_STORE: PASS reference_orders=32 concurrent_writers=2 rollback=1 reopened=1")


def bad_bundle(work):
    saved = SOURCE.read_bytes()
    source = work / "bad.mrg"
    for data in (saved[:-1], saved + b"x", saved[:20] + bytes([saved[20] ^ 1]) + saved[21:]):
        source.write_bytes(data)
        try:
            load(source)
        except ValueError:
            continue
        raise AssertionError("accepted malformed administrative bundle")


def graphics(package, work, preview):
    from window import AdminWindow, Gtk
    from gi.repository import Gdk, GLib

    assert Gtk.init_check()[0]
    db = work / "gui.sqlite"
    store = Store(db)
    app = AdminWindow(package, store)
    app.window.show_all()
    app.navigation[3].emit("clicked")
    assert app.stack.get_visible_child_name() == "3"
    assert app.fields[0].get_accessible().get_name() == package.labels["customer"]
    assert app.filter_box.get_accessible().get_name() == package.labels["filter"]
    app.create_button.emit("clicked")
    assert "cliente" in app.feedback.get_text() and len(app.orders) == 0

    for i, (customer, first, second) in enumerate((("Lumen", 100, 200), ("Norte", 450, 700),
                                                     ("Taller Rivera", 855, 1770), ("Casa Verde", 3250, 4600))):
        for entry, value in zip(app.fields, (customer, str(first), str(second))):
            entry.set_text(value)
        if i == 0:
            app.fields[-1].emit("activate")
            assert "339 centavos" in app.feedback.get_text()
            app.advance.emit("clicked")
            app.advance.emit("clicked")
            assert not app.advance.get_sensitive()
        else:
            app.create_button.emit("clicked")
    app.cancel.emit("clicked")
    assert "Cancelado" in app.movements.get_text()
    app.filter_box.set_active(3)
    assert len(app.orders) == 1 and app.orders[0][1] == "Lumen"
    app.filter_box.set_active(0)
    assert len(app.orders) == 4 and "339 centavos" in app.completed.get_text()
    app.selection.select_path(3)
    assert "Pendiente → Confirmado → Completado" in app.movements.get_text()
    if preview:
        assert not preview.exists()
        loop = GLib.MainLoop()
        GLib.timeout_add(200, loop.quit)
        loop.run()
        app.window.get_display().sync()
        width, height = app.window.get_size()
        image = Gdk.pixbuf_get_from_window(app.window.get_window(), 0, 0, width, height)
        assert image is not None and len(set(image.get_pixels())) > 20
        image.savev(str(preview), "png", [], [])
    app.window.destroy()
    store.close()
    store = Store(db)
    try:
        reopened = AdminWindow(package, store)
        assert len(reopened.orders) == 4 and "339 centavos" in reopened.completed.get_text()
        reopened.window.destroy()
    finally:
        store.close()
    print("MRG_ADMIN_GTK: PASS register=4 native_keyboard=1 filter=1 transitions=3 reopened=1")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--headless", action="store_true")
    parser.add_argument("--preview", type=Path)
    args = parser.parse_args()
    with TemporaryDirectory(prefix="mrg-admin-contracts-") as folder:
        root = Path(folder)
        package = load(SOURCE)
        bad_bundle(root)
        functional(package, root)
        if not args.headless:
            graphics(package, root, args.preview)
