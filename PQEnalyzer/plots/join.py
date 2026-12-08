"""Per-window "Join files" toggle for desktop plots."""


class JoinControl:
    """Remember whether one window draws its files as one joined series."""

    def __init__(self, figure, joined, on_change):
        self.joined = joined
        self.on_change = on_change
        self.checkbox = None
        toolbar = figure.canvas.toolbar
        if hasattr(toolbar, "tk"):
            from tkinter import BooleanVar, ttk

            self.checked = BooleanVar(master=toolbar, value=joined)
            self.checkbox = ttk.Checkbutton(
                toolbar, text="Join files", variable=self.checked,
                takefocus=True, command=self.toggle,
            )
            self.checkbox.pack(side="left", padx=(12, 4))

    def toggle(self):
        self.set_joined(not self.joined)

    def set_joined(self, joined):
        self.joined = joined
        if self.checkbox is not None:
            self.checked.set(joined)
        self.on_change()
