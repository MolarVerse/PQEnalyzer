"""Clicking a desktop plot line names its file."""

import os
import sys

import matplotlib.pyplot as plt
import pytest


def _click(app, canvas, ax, x, y):
    widget = canvas.get_tk_widget()
    px, py = ax.transData.transform((x, y))
    point = {"x": int(round(px)), "y": widget.winfo_height() - int(round(py))}
    for event in ("<ButtonPress-1>", "<ButtonRelease-1>"):
        widget.event_generate(event, **point)
    app.update()


@pytest.mark.e2e
def test_click_line_shows_file_and_click_elsewhere_clears(monkeypatch, tmp_path):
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
        app.open_focus_plot("TEMPERATURE")
        plot = app.list_of_plots[-1]
        canvas = plot.figure.canvas
        canvas.manager.show()
        app.update()
        canvas.draw()
        first, second = plot.ax.lines[:2]
        x, y = (values[2] for values in second.get_data())

        _click(app, canvas, plot.ax, x, y)

        assert plot.line_picker.selected == "md-02.en"
        text = plot.line_picker.annotation.get_text()
        assert text.startswith("md-02.en\n")
        assert first.get_alpha() < second.get_alpha()

        plot.redraw()
        assert plot.line_picker.annotation.get_text().startswith("md-02.en")

        left, top = plot.ax.get_xlim()[0], plot.ax.get_ylim()[1]
        _click(app, canvas, plot.ax, left, top)
        assert plot.line_picker.selected is None
        assert plot.line_picker.annotation is None
    finally:
        app.destroy()
        plt.switch_backend(backend)
