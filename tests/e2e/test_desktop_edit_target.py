"""Desktop settings always identify the plot that receives an edit."""

import os
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pytest


@pytest.mark.e2e
def test_mean_only_changes_the_named_plot(monkeypatch, tmp_path):
    if sys.platform.startswith("linux") and not os.environ.get("DISPLAY"):
        pytest.skip("This test needs a display.")
    from PQEnalyzer.apps import App
    from PQEnalyzer.readers import create_reader

    backend = plt.get_backend()
    monkeypatch.setenv("PQENALYZER_CONFIG_DIR", str(tmp_path))
    plt.switch_backend("TkAgg")
    monkeypatch.setattr(plt, "show", lambda: None)
    app = App(create_reader([str(Path("tests/data/md-01.en"))]))
    try:
        app.build()
        label = app.statistics_controls_view.edit_target
        assert label.cget("text") == "Settings for the next plot"
        app.open_focus_plot("PRESSURE")
        app.open_focus_plot("TEMPERATURE")
        pressure, temperature = app.list_of_plots
        assert label.cget("text") == "Editing: TEMPERATURE time series"

        canvas = pressure.figure.canvas
        canvas.manager.show()
        app.update()
        canvas.draw()
        widget = canvas.get_tk_widget()
        x, y = pressure.ax.transAxes.transform((0.5, 0.5))
        widget.event_generate("<ButtonPress-1>", x=int(x), y=widget.winfo_height()-int(y))
        widget.event_generate("<ButtonRelease-1>", x=int(x), y=widget.winfo_height()-int(y))
        app.update()
        assert label.cget("text") == "Editing: PRESSURE time series"
        temp_lines = list(temperature.ax.lines)
        app.mean.toggle()
        assert any(line.get_label().startswith("Mean") for line in pressure.ax.lines)
        assert list(temperature.ax.lines) == temp_lines
        assert not temperature.options.mean

        plt.close(temperature.figure)
        app.update()
        assert label.cget("text") == "Editing: PRESSURE time series"
        plt.close(pressure.figure)
        app.update()
        assert label.cget("text") == "Settings for the next plot"

        app._App__plot_button_event(1)
        assert label.cget("text").endswith(" histogram")
    finally:
        app.destroy()
        plt.switch_backend(backend)
