"""Extend the F15 GTK window with persistent order administration."""
import sqlite3

from package import Package
from service import Admin
from store import COMPLETED, Rejected, STATES
from view import Frontend, Gtk, card, column, label, put, row, style, value
from gi.repository import GObject

PAGE = 3
PAGE_SIZE = 50


class AdminWindow(Frontend):
    def __init__(self, package: Package, store):
        super().__init__(package.ui)
        self.admin = Admin(package, store)
        self.db = store
        self.labels = package.labels
        self.window.set_title("Pedidos MRG")
        self.window.set_default_size(1160, 880)
        self.cursors = [None]
        self.selected = None

        sidebar = self.navigation[0].get_parent()
        button = Gtk.Button(label=self.labels["section"])
        button.connect("clicked", self.navigate, PAGE)
        self.navigation.append(put(sidebar, button))
        page = style(column(14), "page")
        scroller = Gtk.ScrolledWindow()
        scroller.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        scroller.add(page)
        self.stack.add_named(scroller, str(PAGE))
        put(page, label(self.labels["heading"], "title"))
        self.build_form(page)
        self.build_orders(page)
        self.refresh_orders()

    def navigate(self, sender, page):
        super().navigate(sender, page)
        if page == PAGE:
            self.refresh_orders()
            self.fields[0].grab_focus()

    def button(self, box, text, handler, *args, primary=False):
        button = style(Gtk.Button(label=text), "primary" if primary else "quiet")
        button.set_halign(Gtk.Align.START)
        button.connect("clicked", handler, *args)
        return put(box, button)

    def build_form(self, page):
        form = card("Nuevo pedido")
        grid = row()
        self.fields = []
        for key in ("customer", "first", "second"):
            area = column(5)
            entry = Gtk.Entry()
            entry.set_width_chars(14)
            entry.set_max_length(80 if key == "customer" else 16)
            if key != "customer":
                entry.set_input_purpose(Gtk.InputPurpose.DIGITS)
            title = put(area, label(self.labels[key], "label"))
            title.set_mnemonic_widget(entry)
            entry.get_accessible().set_name(self.labels[key])
            entry.connect("activate", self.create)
            self.fields.append(put(area, entry))
            put(grid, area, True)
        put(form, grid)
        self.create_button = self.button(form, self.labels["create"], self.create, primary=True)
        self.feedback = put(form, label(""))
        self.feedback.get_accessible().set_name("Resultado de la operación")
        put(page, form)

    def build_orders(self, page):
        area = card(self.labels["orders"])
        controls = row()
        prompt = put(controls, label(self.labels["filter"], "label"))
        self.filter_box = Gtk.ComboBoxText()
        for name in ("Todos", *STATES):
            self.filter_box.append_text(name)
        self.filter_box.set_active(0)
        self.filter_box.get_accessible().set_name(self.labels["filter"])
        prompt.set_mnemonic_widget(self.filter_box)
        self.filter_box.connect("changed", self.filter_changed)
        put(controls, self.filter_box)
        self.previous = self.button(controls, "Anterior", self.move_page, -1)
        self.following = self.button(controls, "Siguiente", self.move_page, 1)
        put(area, controls)

        self.orders = Gtk.ListStore(GObject.TYPE_INT64, str, str, str, int, int)
        table = Gtk.TreeView(model=self.orders)
        table.get_accessible().set_name(self.labels["orders"])
        for index, name in enumerate(("N.º", "Cliente", "Total (centavos)", self.labels["status"])):
            renderer = Gtk.CellRendererText(xpad=7, ypad=5)
            table.append_column(Gtk.TreeViewColumn(name, renderer, text=index))
        self.selection = table.get_selection()
        self.selection.connect("changed", self.show_selection)
        scroller = Gtk.ScrolledWindow()
        scroller.set_min_content_height(175)
        scroller.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        scroller.add(table)
        put(area, scroller, True)
        actions = row()
        self.advance = self.button(actions, self.labels["advance"], self.change, "advance")
        self.cancel = self.button(actions, self.labels["cancel"], self.change, "cancel")
        put(area, actions)
        self.movements = put(area, label(""))
        self.movements.get_accessible().set_name(self.labels["events"])
        put(page, area, True)
        summary = card(self.labels["metrics"])
        self.counts = put(summary, label(""))
        self.completed = put(summary, label("", "section-title"))
        put(page, summary)

    def flash(self, message, error=False):
        self.feedback.set_text(message)
        context = self.feedback.get_style_context()
        if error:
            context.add_class("error")
        else:
            context.remove_class("error")

    def create(self, _sender):
        try:
            order = self.admin.create(*(field.get_text() for field in self.fields))
        except Rejected as error:
            self.flash(str(error), True)
            return
        except sqlite3.Error:
            self.flash("No se pudo escribir en la base de datos.", True)
            return
        self.flash(f"Pedido {order.id} registrado por {value(order.total)} centavos.")
        for field in self.fields:
            field.set_text("")
        self.filter_box.set_active(0)
        self.cursors = [None]
        self.refresh_orders(order.id)
        self.fields[0].grab_focus()

    def filter_changed(self, _sender):
        self.cursors = [None]
        self.refresh_orders()

    def move_page(self, _sender, direction):
        if direction < 0 and len(self.cursors) > 1:
            self.cursors.pop()
        elif direction > 0 and self.next_cursor is not None:
            self.cursors.append(self.next_cursor)
        self.refresh_orders()

    def refresh_orders(self, selected_id=None):
        state = self.filter_box.get_active() - 1
        items = self.db.list(None if state < 0 else state, PAGE_SIZE + 1, self.cursors[-1])
        self.next_cursor = items[PAGE_SIZE - 1].id if len(items) > PAGE_SIZE else None
        self.previous.set_sensitive(len(self.cursors) > 1)
        self.following.set_sensitive(self.next_cursor is not None)
        self.orders.clear()
        validate_selection = None
        for item in items[:PAGE_SIZE]:
            index = self.orders.append((item.id, item.customer, value(item.total), STATES[item.status],
                                        item.status, item.generation))
            if item.id == selected_id:
                validate_selection = index
        if validate_selection is not None:
            self.selection.select_iter(validate_selection)
        else:
            self.show_selection(self.selection)
        counts, total = self.db.summary()
        self.counts.set_text("   ·   ".join(f"{name}: {value(count)}" for name, count in zip(STATES, counts)))
        self.completed.set_text(f"Total completado: {value(total)} centavos")

    def show_selection(self, selection):
        model, index = selection.get_selected()
        if index is None:
            self.selected = None
            self.movements.set_text("Selecciona un pedido para consultar sus movimientos.")
            mutable = False
        else:
            order_id, status, generation = (model[index][i] for i in (0, 4, 5))
            self.selected = order_id, generation
            events = self.db.movements(order_id)
            self.movements.set_text(self.labels["events"] + ": " + " → ".join(STATES[m.status] for m in events))
            mutable = status < COMPLETED
        self.advance.set_sensitive(mutable)
        self.cancel.set_sensitive(mutable)

    def change(self, _sender, action):
        if self.selected is None:
            return
        order_id, generation = self.selected
        try:
            order = self.admin.change(order_id, generation, action)
        except Rejected as error:
            self.flash(str(error), True)
        except sqlite3.Error:
            self.flash("No se pudo escribir en la base de datos.", True)
        else:
            self.flash(f"Pedido {order.id}: {STATES[order.status]}.")
        self.refresh_orders(order_id)
