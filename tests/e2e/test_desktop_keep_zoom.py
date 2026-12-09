"""Auto-Refresh keeps a zoomed view; Home follows the data again."""

import os
import shutil
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pytest


def _rows(count):
    base = Path("tests/data/md-03.en").read_text().splitlines()
    return [" ".join([str(index + 1), *base[index % len(base)].split()[1:]])
            + "\n" for index in range(count)]


@pytest.mark.e2e
def test_refresh_keeps_zoom_until_home(monkeypatch, tmp_path):
    if sys.platform.startswith("linux") and not os.environ.get("DISPLAY"):
        pytest.skip("This test needs a display.")
    from PQEnalyzer.apps import App
    from PQEnalyzer.readers import create_reader

    rows = _rows(300)
    run = tmp_path / "run.en"
    run.write_text("".join(rows[:200]))
    shutil.copy("tests/data/md-03.info", tmp_path / "run.info")
    backend = plt.get_backend()
    monkeypatch.setenv("PQENALYZER_CONFIG_DIR", str(tmp_path / "config"))
    plt.switch_backend("TkAgg")
    monkeypatch.setattr(plt, "show", lambda: None)
    app = App(create_reader([str(run)]))
    try:
        app.build()
        app.open_focus_plot("TEMPERATURE")
        plot = app.list_of_plots[-1]
        plot.figure.canvas.manager.show()
        app.update()
        plot.figure.canvas.draw()
        toolbar = plot.figure.canvas.toolbar
        toolbar.push_current()
        plot.ax.set_xlim(50, 80)
        toolbar.push_current()

        with open(run, "a", encoding="utf-8") as handle:
            handle.write("".join(rows[200:250]))
        app.reader.read_changed({run.resolve()})
        plot.redraw()
        assert plot.ax.get_xlim() == (50, 80)

        toolbar.home()
        with open(run, "a", encoding="utf-8") as handle:
            handle.write("".join(rows[250:300]))
        app.reader.read_changed({run.resolve()})
        plot.redraw()
        assert plot.ax.get_xlim()[1] >= 300
    finally:
        app.destroy()
        plt.switch_backend(backend)
