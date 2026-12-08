"""The desktop file list hides and shows input files in every plot."""

import os
import sys

import matplotlib.pyplot as plt
import pytest


@pytest.mark.e2e
def test_file_list_hides_files_in_open_plots(monkeypatch, tmp_path):
    if sys.platform.startswith("linux") and not os.environ.get("DISPLAY"):
        pytest.skip("This test needs a display.")
    from PQEnalyzer.apps import App
    from PQEnalyzer.readers import create_reader

    backend = plt.get_backend()
    monkeypatch.setenv("PQENALYZER_CONFIG_DIR", str(tmp_path))
    plt.switch_backend("TkAgg")
    monkeypatch.setattr(plt, "show", lambda: None)
    files = ["tests/data/md-01.en", "tests/data/md-02.en",
             "tests/data/md-03.en"]
    app = App(create_reader(files))
    try:
        app.build()
        assert app.files_button.cget("text") == "Files: 3 shown"
        app.open_focus_plot("TEMPERATURE")
        app._App__plot_button_event(2)
        plot, dashboard = app.list_of_plots
        plot.join_control.set_joined(False)
        assert len(plot.ax.lines) == 3

        app.files_button.invoke()
        file_list = app.file_list_window
        assert app.open_file_list() is file_list
        file_list.checkboxes[1].toggle()
        app.update()

        assert app.files_button.cget("text") == "Files: 2 of 3 shown"
        assert [line.get_gid() for line in plot.ax.lines] == [
            "md-01.en", "md-03.en"]
        assert {line.get_gid() for line in dashboard.axes[0].lines} <= {
            "md-01.en", "md-03.en"}

        file_list.hide_all.invoke()
        app.update()
        assert len(plot.ax.lines) == 0
        assert [text.get_text() for text in plot.ax.texts] == [
            "All files hidden"]

        file_list.show_all.invoke()
        app.update()
        assert len(plot.ax.lines) == 3
        assert app.files_button.cget("text") == "Files: 3 shown"
    finally:
        app.destroy()
        plt.switch_backend(backend)
