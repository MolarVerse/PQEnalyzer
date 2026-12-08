"""Closed desktop plot windows release their data."""

import gc
import os
import sys
import weakref
from pathlib import Path

import matplotlib.pyplot as plt
import pytest


@pytest.mark.e2e
def test_closed_plots_are_freed(monkeypatch, tmp_path):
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
        app.open_focus_plot("PRESSURE")
        app._App__plot_button_event(2)
        app.open_focus_plot("TEMPERATURE")
        pressure, dashboard, temperature = app.list_of_plots
        closed = [weakref.ref(pressure), weakref.ref(dashboard)]

        plt.close(pressure.figure)
        plt.close(dashboard.figure)
        app.update()
        del pressure, dashboard
        gc.collect()

        assert app.list_of_plots == [temperature]
        assert [ref() for ref in closed] == [None, None]
        plt.close(temperature.figure)
        app.update()
        assert app.list_of_plots == []
        assert app.selected_plot is None
    finally:
        app.destroy()
        plt.switch_backend(backend)
