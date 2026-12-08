"""Desktop window that shows or hides individual input files."""

import re
import tkinter

import customtkinter as ctk

from ..plots.labels import unique_path_labels


def natural_key(text):
    """Sort run-2 before run-10."""
    return [int(part) if part.isdigit() else part.lower()
            for part in re.split(r"(\d+)", text)]


def file_summary(total, hidden):
    """Return the Files button text."""
    shown = total - len(hidden)
    if not hidden:
        return f"Files: {total} shown"
    return f"Files: {shown} of {total} shown"


class FileListWindow:
    """List every input file with a Show checkbox."""

    def __init__(self, app, style_widgets):
        self.app = app
        labels = unique_path_labels(app.reader.filenames)
        self.window = ctk.CTkToplevel(app)
        self.window.title("PQEnalyzer - Files")
        self.window.geometry(f"320x{min(480, 110 + 30 * len(labels))}")
        self.window.grid_columnconfigure((0, 1), weight=1)
        self.window.grid_rowconfigure(1, weight=1)

        self.show_all = ctk.CTkButton(self.window, text="Show all",
                                      command=lambda: self.set_all(True))
        self.hide_all = ctk.CTkButton(self.window, text="Hide all",
                                      command=lambda: self.set_all(False))
        self.show_all.grid(row=0, column=0, padx=(10, 5), pady=10, sticky="ew")
        self.hide_all.grid(row=0, column=1, padx=(5, 10), pady=10, sticky="ew")

        self.list_frame = ctk.CTkScrollableFrame(self.window)
        self.list_frame.grid(row=1, column=0, columnspan=2, padx=10,
                             pady=(0, 10), sticky="nsew")
        self.variables = [None] * len(labels)
        self.checkboxes = [None] * len(labels)
        order = sorted(range(len(labels)), key=lambda i: natural_key(labels[i]))
        for row, index in enumerate(order):
            label = labels[index]
            variable = tkinter.BooleanVar(
                master=self.window, value=index not in app.hidden_files)
            checkbox = ctk.CTkCheckBox(
                self.list_frame, text=label, variable=variable,
                command=lambda index=index: self.changed(index))
            checkbox.grid(row=row, column=0, padx=5, pady=3, sticky="w")
            self.variables[index] = variable
            self.checkboxes[index] = checkbox
        style_widgets([self.show_all, self.hide_all, *self.checkboxes])

    def changed(self, index):
        hidden = set(self.app.hidden_files)
        if self.variables[index].get():
            hidden.discard(index)
        else:
            hidden.add(index)
        self.app.set_hidden_files(hidden)

    def set_all(self, shown):
        for variable in self.variables:
            variable.set(shown)
        self.app.set_hidden_files(
            set() if shown else set(range(len(self.variables))))

    def exists(self):
        try:
            return bool(self.window.winfo_exists())
        except tkinter.TclError:
            return False
