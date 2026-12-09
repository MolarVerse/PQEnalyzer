"""Keyboard access for CustomTkinter controls, which have none built in."""

import tkinter

import customtkinter as ctk

from ..flat_mono import FLAT_MONO_CTK


def make_keyboard_accessible(widget):
    """Let Tab reach ``widget``, show focus, and activate it with keys."""
    if not isinstance(widget, tkinter.Misc):
        return
    if isinstance(widget, ctk.CTkCheckBox):
        activate = widget.toggle
    elif isinstance(widget, ctk.CTkButton):
        activate = widget.invoke
    elif isinstance(widget, ctk.CTkOptionMenu):
        activate = None
        _bind(widget, "<Up>", lambda _event: _step_option(widget, -1))
        _bind(widget, "<Down>", lambda _event: _step_option(widget, 1))
    else:
        return

    tkinter.Frame.configure(widget, takefocus=True)
    if activate is not None:
        for key in ("<space>", "<Return>"):
            _bind(widget, key, lambda _event: activate())
    _bind(widget, "<FocusIn>", lambda _event: _show_focus(widget, True))
    _bind(widget, "<FocusOut>", lambda _event: _show_focus(widget, False))


def _bind(widget, sequence, callback):
    """Bind on the focusable frame; CTk's own bind targets inner widgets."""
    tkinter.Misc.bind(widget, sequence, callback, add="+")


def _step_option(menu, step):
    values = list(menu.cget("values"))
    if not values:
        return
    current = menu.get()
    index = values.index(current) if current in values else -1
    value = values[(index + step) % len(values)]
    menu.set(value)
    command = menu.cget("command")
    if command is not None:
        command(value)


def _focus_style(widget):
    if isinstance(widget, ctk.CTkOptionMenu):
        return {"fg_color": FLAT_MONO_CTK["accent_soft"],
                "button_color": FLAT_MONO_CTK["accent_soft"]}
    style = {"border_width": 3, "border_color": FLAT_MONO_CTK["ink"]}
    if isinstance(widget, ctk.CTkCheckBox):
        style["text_color"] = FLAT_MONO_CTK["accent"]
    return style


def _show_focus(widget, focused):
    if focused:
        style = _focus_style(widget)
        widget._pqenalyzer_style = {key: widget.cget(key) for key in style}
        widget.configure(**style)
        _scroll_into_view(widget)
    elif getattr(widget, "_pqenalyzer_style", None):
        widget.configure(**widget._pqenalyzer_style)
        widget._pqenalyzer_style = None


def _scroll_into_view(widget):
    """Scroll a CTkScrollableFrame so the focused control is visible."""
    parent = widget.master
    while parent is not None and not isinstance(parent, ctk.CTkScrollableFrame):
        parent = getattr(parent, "master", None)
    if parent is None:
        return
    canvas = parent._parent_canvas
    canvas.update_idletasks()
    height = parent.winfo_height() or 1
    top = widget.winfo_rooty() - parent.winfo_rooty()
    first, last = canvas.yview()
    if not first * height <= top <= last * height - widget.winfo_height():
        canvas.yview_moveto(max(0.0, (top - 10) / height))
