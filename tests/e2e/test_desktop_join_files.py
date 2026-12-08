"""Desktop windows can join consecutive files into one run."""

import os
import shutil
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pytest


@pytest.mark.e2e
def test_join_files_checkbox_switches_between_one_and_many_lines(
        monkeypatch, tmp_path):
    if sys.platform.startswith("linux") and not os.environ.get("DISPLAY"):
        pytest.skip("This test needs a display.")
    from PQEnalyzer.apps import App
    from PQEnalyzer.readers import create_reader

    rows = Path("tests/data/md-01.en").read_text().splitlines()
    files = []
    for index in range(10):
        path = tmp_path / f"run-{index + 1}.en"
        path.write_text("".join(
            " ".join([str(int(float(row.split()[0])) + 10 * index),
                      *row.split()[1:]]) + "\n" for row in rows))
        shutil.copy("tests/data/md-01.info", path.with_suffix(".info"))
        files.append(str(path))

    backend = plt.get_backend()
    monkeypatch.setenv("PQENALYZER_CONFIG_DIR", str(tmp_path / "config"))
    plt.switch_backend("TkAgg")
    monkeypatch.setattr(plt, "show", lambda: None)
    app = App(create_reader(files))
    try:
        app.build()
        app.open_focus_plot("TEMPERATURE")
        plot = app.list_of_plots[-1]
        control = plot.join_control
        assert control.checkbox.cget("text") == "Join files"
        assert control.checked.get() is True
        assert len(plot.ax.lines) == 1

        control.checkbox.invoke()
        app.update()
        assert control.checked.get() is False
        assert len(plot.ax.lines) == 10
    finally:
        app.destroy()
        plt.switch_backend(backend)
