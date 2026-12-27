"""Profile, event state and native GTK window contracts for F15."""
import argparse
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zlib import crc32

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "engine/ui_demo"))
from bundle import HEADER, load
from state import FormError, Session

SOURCE = ROOT / "examples/mrg_ui/cotizador.mrg"


def contracts(app):
    session = Session(app)
    assert session.calculate("100", "200").total == 339
    assert session.calculate(" 1 ", "0").total == 40
    for values, field in ((("-1", "0"), 0), (("1", "abc"), 1), (("16777216", "0"), 0),
                          (("16777215", "0"), None), (("1.0", "2"), 0), (("", "0"), 0)):
        try:
            session.calculate(*values)
        except FormError as error:
            assert error.field == field
        else:
            raise AssertionError(f"accepted invalid quote {values}")
    assert len(session.history) == 2 and session.bars()[0][1] == 40 / 339
    for _ in range(1000):
        session.calculate("0", "0")
    assert len(session.history) == 1000 and session.history[0].sequence == 1002

    original = SOURCE.read_bytes()
    bad_pixel = bytearray(original[:-4])
    bad_pixel[HEADER.size] = 255
    damaged = (original[:-1], original + b"x", original[:-1] + bytes([original[-1] ^ 1]),
               bad_pixel + crc32(bad_pixel).to_bytes(4, "little"))
    with TemporaryDirectory(prefix="mrg-ui-check-") as folder:
        local = Path(folder) / "invalid.mrg"
        for blob in damaged:
            local.write_bytes(blob)
            try:
                load(local)
            except ValueError:
                pass
            else:
                raise AssertionError("accepted malformed bundle")
    print("MRG_UI_STATE: PASS invalid_inputs=6 invalid_files=4 history_limit=1000")


def graphics(app, preview):
    from gi.repository import GLib
    from view import Frontend, Gdk, Gtk

    assert Gtk.init_check()[0], "GTK display unavailable"
    frontend = Frontend(app)
    frontend.window.show_all()

    def flush():
        while Gtk.events_pending():
            Gtk.main_iteration_do(False)

    flush()
    assert frontend.stack.get_visible_child_name() == "0"
    frontend.navigation[1].emit("clicked")
    flush()
    assert frontend.stack.get_visible_child_name() == "1"
    frontend.inputs[0].set_text("hola")
    frontend.submit_button.emit("clicked")
    assert frontend.form_error.get_text() and len(frontend.store) == 0
    for index, (a, b) in enumerate(((100, 200), (175, 300), (230, 440), (520, 990), (850, 1365))):
        frontend.inputs[0].set_text(str(a))
        frontend.inputs[1].set_text(str(b))
        if index == 0:
            frontend.inputs[1].emit("activate")
            assert frontend.result.get_text() == "339 centavos"
        else:
            frontend.submit_button.emit("clicked")
    frontend.navigation[2].emit("clicked")
    flush()
    assert frontend.stack.get_visible_child_name() == "2"
    assert len(frontend.store) == len(frontend.chart_bars) == 5
    assert tuple(frontend.store[0]) == ("5", "850", "1.365", "2.254")
    assert frontend.chart_bars[0].get_fraction() == 1
    assert abs(frontend.chart_bars[-1].get_fraction() - 339 / 2254) < 1e-9
    if preview:
        assert not os.path.lexists(preview)
        # Give the native frame clock time to paint into the X11 drawable.
        loop = GLib.MainLoop()
        GLib.timeout_add(200, loop.quit)
        loop.run()
        frontend.window.get_display().sync()
        width, height = frontend.window.get_size()
        image = Gdk.pixbuf_get_from_window(frontend.window.get_window(), 0, 0, width, height)
        assert image is not None and len(set(image.get_pixels())) > 20, frontend.window.get_display().get_name()
        image.savev(str(preview), "png", [], [])
    frontend.window.destroy()
    flush()
    print("MRG_UI_GTK: PASS navigation=3 keyboard=1 history=5 bars=5")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--headless", action="store_true")
    parser.add_argument("--preview", type=Path)
    args = parser.parse_args()
    app = load(SOURCE)
    contracts(app)
    if not args.headless:
        graphics(app, args.preview)
