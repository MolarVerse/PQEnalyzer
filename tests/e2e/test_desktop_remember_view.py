"""Hidden files and the Join files choice survive a restart."""

import os
import sys

import matplotlib.pyplot as plt
import pytest

FILES = ["tests/data/md-01.en", "tests/data/md-02.en", "tests/data/md-03.en"]


@pytest.mark.e2e
def test_hidden_files_and_join_choice_are_remembered(monkeypatch, tmp_path):
    if sys.platform.startswith("linux") and not os.environ.get("DISPLAY"):
        pytest.skip("This test needs a display.")
    from PQEnalyzer.apps import App
    from PQEnalyzer.readers import create_reader

    backend = plt.get_backend()
    monkeypatch.setenv("PQENALYZER_CONFIG_DIR", str(tmp_path))
    plt.switch_backend("TkAgg")
    monkeypatch.setattr(plt, "show", lambda: None)
    try:
        app = App(create_reader(FILES))
        app.build()
        app.open_focus_plot("TEMPERATURE")
        assert app.list_of_plots[-1].join_control.joined is False
        app.list_of_plots[-1].join_control.set_joined(True)
        app.set_hidden_files({1})
        app.destroy()

        app = App(create_reader(FILES))
        app.build()
        assert app.hidden_files == {1}
        assert app.files_button.cget("text") == "Files: 2 of 3 shown"
        app.open_focus_plot("TEMPERATURE")
        plot = app.list_of_plots[-1]
        assert plot.join_control.joined is True
        assert plot.ax.lines[0].get_label().startswith("2 files joined")
        app.destroy()

        app = App(create_reader(FILES[:2]))
        app.build()
        assert app.hidden_files == {1}
        app.set_hidden_files(set())
        app.destroy()

        app = App(create_reader(FILES))
        app.build()
        assert app.hidden_files == set()
        app.destroy()
    finally:
        plt.switch_backend(backend)
