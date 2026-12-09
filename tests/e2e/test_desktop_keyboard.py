"""Desktop controls work with Tab and Space alone."""

import os
import sys

import matplotlib.pyplot as plt
import pytest


def _tab_to(app, target, limit=60):
    start = app.focus_get()
    for _ in range(limit):
        app.focus_get().event_generate("<Tab>")
        app.update()
        if app.focus_get() is target:
            return
        assert app.focus_get() is not start, "Tab returned to the start"
    raise AssertionError(f"Tab never reached {target}")


def _press_space(widget):
    widget.event_generate("<KeyPress-space>")
    widget.event_generate("<KeyRelease-space>")
    widget.update()


@pytest.mark.e2e
def test_tab_and_space_drive_main_window_and_file_list(monkeypatch, tmp_path):
    if sys.platform.startswith("linux") and not os.environ.get("DISPLAY"):
        pytest.skip("This test needs a display.")
    from PQEnalyzer.apps import App
    from PQEnalyzer.readers import create_reader

    backend = plt.get_backend()
    monkeypatch.setenv("PQENALYZER_CONFIG_DIR", str(tmp_path))
    plt.switch_backend("TkAgg")
    monkeypatch.setattr(plt, "show", lambda: None)
    app = App(create_reader(["tests/data/md-01.en", "tests/data/md-02.en"]))
    try:
        app.build()
        app.update()
        app.open_focus_plot("TEMPERATURE")
        plot = app.list_of_plots[-1]
        lines = len(plot.ax.lines)
        app.focus_force()
        app.optionmenu.focus_set() if hasattr(app, "optionmenu") else None
        app.plot_scale_optionemenu.focus_set()
        app.update()
        assert app.mean.winfo_viewable()

        _tab_to(app, app.info_optionmenu)
        first = app.info_optionmenu.get()
        app.info_optionmenu.event_generate("<Down>")
        app.update()
        assert app.info_optionmenu.get() != first
        app.info_optionmenu.event_generate("<Up>")
        app.update()
        assert app.info_optionmenu.get() == first
        _tab_to(app, app.mean)
        assert app.mean.cget("border_color") != app.median.cget("border_color")
        _press_space(app.mean)
        assert app.mean.get() == 1
        assert len(plot.ax.lines) == lines + 1
        _press_space(app.mean)
        assert app.mean.get() == 0
        assert len(plot.ax.lines) == lines

        _tab_to(app, app.files_button)
        _press_space(app.files_button)
        window = app.file_list_window.window
        window.update()
        app.file_list_window.show_all.focus_set()
        window.update()
        first = app.file_list_window.checkboxes[0]
        _tab_to(window, first)
        _press_space(first)
        assert app.files_button.cget("text") == "Files: 1 of 2 shown"
    finally:
        app.destroy()
        plt.switch_backend(backend)
