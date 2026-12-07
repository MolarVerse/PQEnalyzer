"""Per-window legend control for desktop plots."""

MAX_DEFAULT_ENTRIES = 8


class LegendControl:
    """Keep the user's choice when a refresh replaces the legend artist."""

    def __init__(self, figure):
        self.figure = figure
        self.legend = None
        self.preference = None
        self.checkbox = None
        toolbar = figure.canvas.toolbar
        if hasattr(toolbar, "tk"):
            from tkinter import BooleanVar, ttk

            self.checked = BooleanVar(master=toolbar)
            self.checkbox = ttk.Checkbutton(
                toolbar, text="Show legend", variable=self.checked,
                takefocus=True, command=self.toggle,
            )
            self.checkbox.pack(side="left", padx=(12, 4))
        self.attach(None)

    def attach(self, legend):
        self.legend = legend
        visible = self.preference
        if legend is not None:
            if visible is None:
                visible = len(legend.get_texts()) <= MAX_DEFAULT_ENTRIES
            legend.set_visible(visible)
            legend.set_in_layout(False)
        if self.checkbox is not None:
            self.checked.set(legend is not None and visible)
            self.checkbox.state(["disabled" if legend is None else "!disabled"])

    def toggle(self):
        if self.legend is not None:
            self.preference = not self.legend.get_visible()
            self.attach(self.legend)
            self.figure.canvas.draw_idle()
