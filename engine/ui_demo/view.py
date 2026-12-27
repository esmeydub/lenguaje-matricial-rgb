"""GTK widgets for the MRGUI001 scene grammar."""
import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, Gtk

from state import FormError, Session

CSS = b"""
window { background: #eef2f6; color: #142841; font-family: "DejaVu Sans"; font-size: 14px; }
.sidebar { background: #102439; padding: 32px 18px; }
.brand { font-size: 22px; font-weight: 800; color: #ffffff; }
.sidebar button { background: transparent; color: #c8d6e5; border: none; box-shadow: none;
  text-shadow: none; padding: 12px 15px; border-radius: 8px; }
.sidebar button:hover, .sidebar button:focus { background: #203b54; color: white; }
.sidebar button.active { background: #284760; color: white; font-weight: 700; }
.page { padding: 34px 38px; }
.title { color: #142841; font-size: 34px; font-weight: 800; }
.secondary { color: #4c5f73; }
.card { background: white; border: 1px solid #dce5ef; border-radius: 12px; padding: 22px; }
.section-title { font-size: 16px; font-weight: 700; color: #142841; }
.value { font-size: 36px; font-weight: 800; color: #123e4d; }
.label { font-weight: 700; }
.error { color: #a32037; font-weight: 700; }
entry { color: #142841; background: #f5f8fb; border: 1px solid #a9b8c9; padding: 8px; border-radius: 7px; }
entry:focus { border-color: #0d6b77; }
button.primary { background: #12666e; color: white; font-weight: 700; border: 1px solid #12666e;
  padding: 9px 14px; border-radius: 7px; text-shadow: none; box-shadow: none; }
button.primary:hover, button.primary:focus { background: #0c4b53; }
button.quiet { background: white; color: #25455e; border: 1px solid #a9b8c9; text-shadow: none;
  box-shadow: none; padding: 8px 12px; border-radius: 7px; }
button.quiet:hover, button.quiet:focus { background: #e6f0f2; }
treeview.view { background: white; color: #142841; }
treeview.view:selected { background: #d7eaee; color: #142841; }
treeview header button { background: #f1f5f9; color: #294459; border: 0; font-weight: 700; padding: 6px; }
progressbar trough { background: #e5edf3; border: none; border-radius: 4px; min-height: 9px; }
progressbar progress { background: #22808a; border: none; border-radius: 4px; min-height: 9px; }
"""


def style(widget, name):
    widget.get_style_context().add_class(name)
    return widget


def label(text, css=None):
    widget = Gtk.Label(label=text, xalign=0)
    widget.set_line_wrap(True)
    return style(widget, css) if css else widget


def column(spacing=14):
    return Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=spacing)


def row(spacing=12):
    return Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=spacing)


def put(box, widget, expand=False):
    box.pack_start(widget, expand, expand, 0)
    return widget


def value(n):
    return f"{n:,}".replace(",", ".")


def card(title):
    area = style(column(12), "card")
    put(area, label(title, "section-title"))
    return area


class Frontend:
    def __init__(self, app):
        self.session = Session(app)
        css = Gtk.CssProvider()
        css.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), css,
                                                 Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        self.window = Gtk.Window(title="Cotizador MRG")
        self.window.set_default_size(1100, 680)
        self.window.set_size_request(760, 470)
        layout = row(0)
        self.window.add(layout)
        sidebar = style(column(10), "sidebar")
        sidebar.set_size_request(184, -1)
        put(layout, sidebar)
        brand = label("Cotizador", "brand")
        brand.set_margin_bottom(23)
        put(sidebar, brand)
        self.stack = Gtk.Stack()
        put(layout, self.stack, True)
        self.navigation = []
        self.inputs, self.chart_bars = [], []
        for scene in app.scenes:
            page = style(column(18), "page")
            scrolling = Gtk.ScrolledWindow()
            scrolling.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
            scrolling.add(page)
            tag = scene[0]
            self.stack.add_named(scrolling, str(tag.operand))
            button = Gtk.Button(label=tag.label)
            button.connect("clicked", self.navigate, tag.operand)
            self.navigation.append(put(sidebar, button))
            self.make_page(page, scene[1:])
        self.navigate(None, 0)
        self.refresh()

    def navigate(self, _sender, page):
        self.stack.set_visible_child_name(str(page))
        for index, button in enumerate(self.navigation):
            css = button.get_style_context()
            if index == page:
                css.add_class("active")
            else:
                css.remove_class("active")
        if page == 1 and self.inputs:
            self.inputs[0].grab_focus()

    def action(self, area, widget, callback, *args, primary=False):
        button = style(Gtk.Button(label=widget.label), "primary" if primary else "quiet")
        button.set_halign(Gtk.Align.START)
        button.connect("clicked", callback, *args)
        return put(area, button)

    def make_page(self, page, widgets):
        for widget in widgets:
            if widget.tag == 2:
                put(page, label(widget.label, "title" if widget.operand == 0 else "secondary"))
                continue
            if widget.tag == 3:
                self.action(page, widget, self.navigate, widget.operand)
            elif widget.tag == 4:
                if widget.operand == 0:
                    self.form = style(column(), "card")
                    put(page, self.form)
                prompt = put(self.form, label(widget.label + " (centavos)", "label"))
                field = Gtk.Entry()
                field.set_input_purpose(Gtk.InputPurpose.DIGITS)
                field.set_max_length(16)
                field.set_width_chars(25)
                field.set_halign(Gtk.Align.START)
                field.get_accessible().set_name(widget.label + " en centavos")
                prompt.set_mnemonic_widget(field)
                field.connect("activate", self.submit)
                self.inputs.append(put(self.form, field))
            elif widget.tag == 5:
                self.submit_button = self.action(self.form, widget, self.submit, primary=True)
                self.form_error = put(self.form, label("", "error"))
                quote_card = card("Total")
                self.result = put(quote_card, label("—", "value"))
                put(page, quote_card)
            elif widget.tag == 6:
                self.analytics = row(16)
                put(page, self.analytics, True)
                self.make_table(widget.label)
            elif widget.tag == 7:
                chart_card = card(widget.label)
                self.chart = put(chart_card, column(10))
                chart_card.set_size_request(225, -1)
                put(self.analytics, chart_card)

    def make_table(self, title):
        area = card(title)
        self.store = Gtk.ListStore(str, str, str, str)
        table = Gtk.TreeView(model=self.store)
        table.get_accessible().set_name(title)
        for index, name in enumerate(("N.º", "Primer importe", "Segundo importe", "Total")):
            renderer = Gtk.CellRendererText(xalign=0 if index == 0 else 1, ypad=9, xpad=7)
            field = Gtk.TreeViewColumn(name, renderer, text=index)
            table.append_column(field)
        scroller = Gtk.ScrolledWindow()
        scroller.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        scroller.set_min_content_height(239)
        scroller.add(table)
        put(area, scroller, True)
        put(self.analytics, area, True)

    def submit(self, _sender=None):
        try:
            quote = self.session.calculate(*(entry.get_text() for entry in self.inputs))
        except FormError as error:
            self.form_error.set_text(error.message)
            self.result.set_text("—")
            if error.field is not None:
                self.inputs[error.field].grab_focus()
            return
        self.form_error.set_text("")
        self.result.set_text(f"{value(quote.total)} centavos")
        self.refresh()

    def refresh(self):
        self.store.clear()
        for quote in self.session.history:
            self.store.append(tuple(map(value, (quote.sequence, quote.first, quote.second, quote.total))))
        for widget in self.chart.get_children():
            self.chart.remove(widget)
        self.chart_bars.clear()
        for quote, ratio in self.session.bars():
            put(self.chart, label(f"#{quote.sequence}  ·  {value(quote.total)} centavos"))
            bar = Gtk.ProgressBar(fraction=ratio)
            bar.get_accessible().set_name(f"Cotización {quote.sequence}, {value(quote.total)} centavos")
            self.chart_bars.append(put(self.chart, bar))
        if not self.chart_bars:
            put(self.chart, label("Las cotizaciones aparecerán aquí.", "secondary"))
        self.chart.show_all()
