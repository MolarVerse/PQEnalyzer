from pathlib import Path
import shutil
from types import SimpleNamespace

import customtkinter as ctk
import matplotlib.pyplot as plt
import pytest

from PQEnalyzer.apps import app as app_module
from PQEnalyzer.apps import app_layout
from PQEnalyzer.readers import create_reader
from PQEnalyzer.preferences import UserPreferences
from PQEnalyzer.plots.options import PlotOptions


class FakeFlag:

    def __init__(self, value):
        self.value = value

    def get(self):
        return self.value

    def set(self, value):
        self.value = value

    def select(self):
        self.value = True

    def deselect(self):
        self.value = False


class FakeEntry:

    def __init__(self, value=""):
        self.value = value
        self.state = None

    def configure(self, state):
        self.state = state

    def delete(self, start, end):
        self.value = ""

    def insert(self, index, value):
        self.value = value + self.value

    def get(self):
        return self.value


class DummyPlot:
    instances = []

    def __init__(self, app):
        self.app = app
        self.calls = []
        self.instances.append(self)

    def follow(self, info_parameter, interval):
        self.calls.append(("follow", info_parameter, interval))

    def simple(self, info_parameter):
        self.calls.append(("simple", info_parameter))


class FakeWidget:

    def __init__(self, *args, **kwargs):
        self.args = args
        self.kwargs = kwargs
        self.grid_calls = []
        self.bind_calls = []
        self.configured_rows = []
        self.configured_columns = []
        self.value = False

    def grid(self, *args, **kwargs):
        self.grid_calls.append((args, kwargs))

    def lower(self, *args):
        pass

    def grid_rowconfigure(self, *args, **kwargs):
        self.configured_rows.append((args, kwargs))

    def grid_columnconfigure(self, *args, **kwargs):
        self.configured_columns.append((args, kwargs))

    def set(self, value):
        self.value = value

    def get(self):
        return self.value

    def select(self):
        self.value = True

    def deselect(self):
        self.value = False

    def configure(self, *args, **kwargs):
        self.configure_args = args
        self.configure_kwargs = kwargs

    def bind(self, *args, **kwargs):
        self.bind_calls.append((args, kwargs))


@pytest.fixture(autouse=True)
def reset_dummy_plots():
    DummyPlot.instances = []


def make_app(auto_refresh=True):
    app = object.__new__(app_module.App)
    app.preferences = UserPreferences()
    app.appearance_mode = "Light"
    app.plot_scale = 1.0
    app.auto_refresh = FakeFlag(auto_refresh)
    app.reader = SimpleNamespace(filenames=["/tmp/md.en"])
    app.list_of_plots = []
    app.selected_plot = None
    app.statistics_controls_view = SimpleNamespace(
        edit_target=FakeWidget(), NO_TARGET=app_layout.StatisticsControlsView.NO_TARGET)
    app._App__syncing_plot_controls = False
    app._App__restoring_preferences = False
    app._App__pending_files = set()
    app._App__file_watcher = None
    app._App__auto_refresh_after_id = None
    app._App__preferences_after_id = None
    app._App__selected_info = "TEMPERATURE"
    app.after = lambda delay, callback: "after-id"
    app.after_cancel = lambda after_id: None
    return app


def test_apps_package_lazy_loads_gui_module():
    import importlib
    import sys

    sys.modules.pop("PQEnalyzer.apps", None)
    sys.modules.pop("PQEnalyzer.apps.app", None)

    apps = importlib.import_module("PQEnalyzer.apps")

    assert "PQEnalyzer.apps.app" not in sys.modules
    assert apps.App.__name__ == "App"
    assert "PQEnalyzer.apps.app" in sys.modules


def test_gui_icon_path_resolves_from_layout_module():
    assert app_layout.ICON_PATH.is_file()


def test_default_theme_uses_shared_light_palette(monkeypatch):
    calls = []
    monkeypatch.setattr(
        app_layout.ctk,
        "set_appearance_mode",
        lambda value: calls.append(("appearance", value)),
    )
    monkeypatch.setattr(
        app_layout.ctk,
        "set_default_color_theme",
        lambda value: calls.append(("color", value)),
    )
    app_layout.configure_default_theme()

    assert calls == [
        ("appearance", "Light"),
        ("color", "blue"),
    ]


def test_selector_window_keeps_fixed_layout(monkeypatch):
    calls = []

    class FakeWindow:

        def title(self, value):
            calls.append(("title", value))

        def iconphoto(self, *values):
            calls.append(("icon", values))

        def resizable(self, *values):
            calls.append(("resizable", values))

    monkeypatch.setattr(app_layout.Image, "open", lambda path: "image")
    monkeypatch.setattr(
        app_layout.ImageTk,
        "PhotoImage",
        lambda image: "photo",
    )

    app_layout.configure_window(FakeWindow())

    assert ("resizable", (False, False)) in calls


def test_sidebar_exposes_exact_plot_scale_presets(monkeypatch):
    app = SimpleNamespace(plot_scale=1.05)
    scale_selections = []

    monkeypatch.setattr(app_layout.ctk, "CTkFrame", FakeWidget)
    monkeypatch.setattr(app_layout.ctk, "CTkLabel", FakeWidget)
    monkeypatch.setattr(app_layout.ctk, "CTkButton", FakeWidget)
    monkeypatch.setattr(app_layout.ctk, "CTkOptionMenu", FakeWidget)
    monkeypatch.setattr(app_layout.ctk, "CTkImage", FakeWidget)
    monkeypatch.setattr(app_layout.ctk, "CTkFont", FakeWidget)
    monkeypatch.setattr(app_layout.Image, "open", lambda path: "image")

    view = app_layout.SidebarView(app, scale_selections.append)
    view.plot_scale_optionemenu.kwargs["command"]("100%")

    assert view.plot_scale_label.kwargs["text"] == "Plot text size:"
    assert scale_selections == ["100%"]
    assert "95%" in view.plot_scale_optionemenu.kwargs["values"]
    assert "100%" in view.plot_scale_optionemenu.kwargs["values"]
    assert "105%" in view.plot_scale_optionemenu.kwargs["values"]
    assert view.plot_scale_optionemenu.value == "105%"
    assert app.plot_scale_optionemenu is view.plot_scale_optionemenu


def test_flat_mono_font_uses_an_installed_family(monkeypatch):
    captured = {}
    monkeypatch.setattr(
        app_layout.tkinter_font, "families", lambda: ("Menlo", "Helvetica"))
    monkeypatch.setattr(
        app_layout.ctk, "CTkFont",
        lambda **options: captured.update(options) or options,
    )

    app_layout._flat_mono_font()

    assert captured["family"] == "Menlo"


@pytest.mark.parametrize(
    "value, expected",
    [
        ("", True),
        (".", True),
        ("1", True),
        ("1.5", True),
        ("0", True),
        ("abc", False),
        ("1.2.3", False),
        ("-1", False),
    ],
)
def test_validate_number(value, expected):
    assert app_module.App.validate_number(None, value) is expected


def test_parse_positive_float_uses_default_for_empty_entry():
    assert app_module.App.parse_positive_float(None, "", 1.0,
                                               "Interval") == 1.0
    assert app_module.App.parse_positive_float(None, ".", 1.0,
                                               "Interval") == 1.0


def test_parse_positive_float_rejects_non_positive_values():
    with pytest.raises(ValueError, match="Interval must be greater than zero"):
        app_module.App.parse_positive_float(None, "0", 1.0, "Interval")


def test_toggle_entry_state_resets_entry_before_insert():
    entry = FakeEntry("previous")

    app_module.App.toggle_entry_state(None, FakeFlag(True), entry, "1.0")

    assert entry.state == "normal"
    assert entry.value == "1.0"


def test_toggle_entry_state_clears_entry_when_disabled():
    entry = FakeEntry("previous")

    app_module.App.toggle_entry_state(None, FakeFlag(False), entry, "1.0")

    assert entry.state == "disabled"
    assert entry.value == ""


def test_destroy_closes_plots_and_tk_window(monkeypatch):
    calls = []

    monkeypatch.setattr(plt, "close", lambda target: calls.append(
        ("close", target)))
    monkeypatch.setattr(app_module.App, "quit",
                        lambda self: calls.append(("quit", None)))
    monkeypatch.setattr(ctk.CTk, "destroy",
                        lambda self: calls.append(("destroy", None)))

    app_module.App.destroy(object.__new__(app_module.App))

    assert calls == [("close", "all"), ("quit", None), ("destroy", None)]


def test_build_creates_gui_view_classes(monkeypatch):
    app = object.__new__(app_module.App)
    calls = []

    def view_factory(name):

        class FakeView:

            def __init__(self, *args):
                self.args = args
                calls.append((name, self, args))

        return FakeView

    monkeypatch.setattr(app_module, "SidebarView", view_factory("sidebar"))
    monkeypatch.setattr(app_module, "PlotControlsView",
                        view_factory("plot"))
    monkeypatch.setattr(app_module, "ParameterSelectorView",
                        view_factory("parameter"))
    monkeypatch.setattr(app_module, "StatisticsControlsView",
                        view_factory("statistics"))

    app_module.App.build(app)

    assert [call[0] for call in calls] == [
        "sidebar",
        "plot",
        "parameter",
        "statistics",
    ]
    assert app.sidebar_view is calls[0][1]
    assert app.plot_controls_view is calls[1][1]
    assert app.parameter_selector_view is calls[2][1]
    assert app.statistics_controls_view is calls[3][1]
    assert all(call[2][0] is app for call in calls)
    assert all(len(call[2]) > 1 for call in calls[:3])


def test_parameter_selector_view_sets_initial_selection(monkeypatch):
    app = SimpleNamespace(info=["TEMPERATURE", "PRESSURE"])
    selected = []

    monkeypatch.setattr(app_layout.ctk, "CTkFrame", FakeWidget)
    monkeypatch.setattr(app_layout.ctk, "CTkLabel", FakeWidget)
    monkeypatch.setattr(app_layout.ctk, "CTkOptionMenu", FakeWidget)
    monkeypatch.setattr(app_layout.ctk, "CTkFont",
                        lambda *args, **kwargs: ("font", args, kwargs))

    view = app_layout.ParameterSelectorView(app, selected.append)

    assert selected == ["TEMPERATURE"]
    assert app.info_frame is view.frame
    assert app.info_label is view.label
    assert app.info_optionmenu is view.optionmenu
    assert app.info_optionmenu.kwargs["values"] == ["TEMPERATURE", "PRESSURE"]
    assert app.info_optionmenu.kwargs["command"] == selected.append


def test_plot_controls_view_exposes_dashboard_button(monkeypatch):
    app = SimpleNamespace(
        register=lambda callback: callback,
        validate_number=lambda value: True,
        toggle_entry_state=lambda event, entry, default="": None,
    )

    monkeypatch.setattr(app_layout.ctk, "CTkFrame", FakeWidget)
    monkeypatch.setattr(app_layout.ctk, "CTkCheckBox", FakeWidget)
    monkeypatch.setattr(app_layout.ctk, "CTkEntry", FakeWidget)
    monkeypatch.setattr(app_layout.ctk, "CTkLabel", FakeWidget)
    monkeypatch.setattr(app_layout.ctk, "CTkButton", FakeWidget)
    monkeypatch.setattr(app_layout.tkinter, "BooleanVar",
                        lambda: FakeFlag(False))

    view = app_layout.PlotControlsView(
        app,
        lambda event: event,
        lambda: None,
    )

    assert app.button_dashboard is view.dashboard_button
    assert app.button_dashboard.kwargs["text"] == "Live Monitor"
    assert app.check_nodata is view.no_data_checkbox
    assert app.check_nodata.kwargs["text"] == "Hide Raw Data"
    assert app.check_auto_refresh is view.auto_refresh_checkbox
    assert app.check_auto_refresh.kwargs["text"] == "Auto-Refresh"
    assert app.auto_refresh.value is True
    assert not hasattr(app, "button_refresh")


def test_no_data_checkbox_runs_plot_options_callback(monkeypatch):
    calls = []
    app = SimpleNamespace(
        register=lambda callback: callback,
        validate_number=lambda value: True,
        toggle_entry_state=lambda event, entry, default="": None,
    )

    monkeypatch.setattr(app_layout.ctk, "CTkFrame", FakeWidget)
    monkeypatch.setattr(app_layout.ctk, "CTkCheckBox", FakeWidget)
    monkeypatch.setattr(app_layout.ctk, "CTkEntry", FakeWidget)
    monkeypatch.setattr(app_layout.ctk, "CTkLabel", FakeWidget)
    monkeypatch.setattr(app_layout.ctk, "CTkButton", FakeWidget)
    monkeypatch.setattr(app_layout.tkinter, "BooleanVar",
                        lambda: FakeFlag(False))

    view = app_layout.PlotControlsView(
        app,
        lambda event: event,
        lambda: None,
        lambda: calls.append("redraw"),
    )

    view.no_data_checkbox.kwargs["command"]()

    assert calls == ["redraw"]


def test_statistics_controls_view_exposes_plot_state_attributes(monkeypatch):
    app = SimpleNamespace(
        register=lambda callback: callback,
        validate_number=lambda value: True,
        toggle_entry_state=lambda event, entry, default="": None,
    )

    monkeypatch.setattr(app_layout.ctk, "CTkFrame", FakeWidget)
    monkeypatch.setattr(app_layout.ctk, "CTkLabel", FakeWidget)
    monkeypatch.setattr(app_layout.ctk, "CTkCheckBox", FakeWidget)
    monkeypatch.setattr(app_layout.ctk, "CTkEntry", FakeWidget)
    monkeypatch.setattr(app_layout.ctk, "CTkFont",
                        lambda *args, **kwargs: ("font", args, kwargs))

    view = app_layout.StatisticsControlsView(app)

    assert app.settings_frame is view.frame
    assert app.statistics_frame is view.statistics_frame
    assert app.time_series_frame is view.time_series_frame
    assert app.mean is view.mean
    assert app.median is view.median
    assert app.cummulative_average is view.cumulative_average
    assert app.difference is view.difference
    assert app.running_average is view.running_average
    assert view.window_size_label.kwargs["text"] == "Window length (samples):"
    assert app.window_size is view.window_size
    assert view.mean.args[0] is view.statistics_frame
    assert view.median.args[0] is view.statistics_frame
    assert view.cumulative_average.args[0] is view.time_series_frame
    assert view.difference.args[0] is view.time_series_frame
    assert view.running_average.args[0] is view.time_series_frame
    assert view.window_size.args[0] is view.time_series_frame


def test_difference_checkbox_enables_no_data(monkeypatch):
    class FakeBoolean:

        def __init__(self):
            self.value = False

        def set(self, value):
            self.value = value

    app = SimpleNamespace(
        register=lambda callback: callback,
        validate_number=lambda value: True,
        toggle_entry_state=lambda event, entry, default="": None,
        plot_main_data=FakeBoolean(),
    )

    monkeypatch.setattr(app_layout.ctk, "CTkFrame", FakeWidget)
    monkeypatch.setattr(app_layout.ctk, "CTkLabel", FakeWidget)
    monkeypatch.setattr(app_layout.ctk, "CTkCheckBox", FakeWidget)
    monkeypatch.setattr(app_layout.ctk, "CTkEntry", FakeWidget)
    monkeypatch.setattr(app_layout.ctk, "CTkFont",
                        lambda *args, **kwargs: ("font", args, kwargs))

    view = app_layout.StatisticsControlsView(app)
    view.difference.get = lambda: True

    view.difference.kwargs["command"]()

    assert app.plot_main_data.value is True


def test_statistics_control_callback_runs_after_difference_default(
        monkeypatch):
    calls = []

    class FakeBoolean:

        def __init__(self):
            self.value = False

        def set(self, value):
            self.value = value

    app = SimpleNamespace(
        register=lambda callback: callback,
        validate_number=lambda value: True,
        toggle_entry_state=lambda event, entry, default="": None,
        plot_main_data=FakeBoolean(),
    )

    monkeypatch.setattr(app_layout.ctk, "CTkFrame", FakeWidget)
    monkeypatch.setattr(app_layout.ctk, "CTkLabel", FakeWidget)
    monkeypatch.setattr(app_layout.ctk, "CTkCheckBox", FakeWidget)
    monkeypatch.setattr(app_layout.ctk, "CTkEntry", FakeWidget)
    monkeypatch.setattr(app_layout.ctk, "CTkFont",
                        lambda *args, **kwargs: ("font", args, kwargs))

    view = app_layout.StatisticsControlsView(app, lambda: calls.append("run"))
    view.difference.value = True

    view.difference.kwargs["command"]()

    assert app.plot_main_data.value is True
    assert calls == ["run"]


def test_window_size_entry_runs_statistics_control_callback(monkeypatch):
    calls = []
    app = SimpleNamespace(
        register=lambda callback: callback,
        validate_number=lambda value: True,
        toggle_entry_state=lambda event, entry, default="": None,
        plot_main_data=FakeFlag(False),
    )

    monkeypatch.setattr(app_layout.ctk, "CTkFrame", FakeWidget)
    monkeypatch.setattr(app_layout.ctk, "CTkLabel", FakeWidget)
    monkeypatch.setattr(app_layout.ctk, "CTkCheckBox", FakeWidget)
    monkeypatch.setattr(app_layout.ctk, "CTkEntry", FakeWidget)
    monkeypatch.setattr(app_layout.ctk, "CTkFont",
                        lambda *args, **kwargs: ("font", args, kwargs))

    view = app_layout.StatisticsControlsView(app, lambda: calls.append("run"))
    event_name, callback = view.window_size.bind_calls[0][0]

    callback(None)

    assert event_name == "<KeyRelease>"
    assert calls == ["run"]


def test_plot_button_runs_simple_time_plot_with_auto_refresh(monkeypatch):
    app = make_app(auto_refresh=True)
    monkeypatch.setattr(app_module, "PlotTime", DummyPlot)

    app_module.App._App__plot_button_event(app, 0)

    assert app.list_of_plots == DummyPlot.instances
    assert DummyPlot.instances[0].calls == [("simple", "TEMPERATURE")]


def test_plot_button_runs_simple_histogram(monkeypatch):
    app = make_app(auto_refresh=False)
    monkeypatch.setattr(app_module, "PlotHistogram", DummyPlot)

    app_module.App._App__plot_button_event(app, 1)

    assert app.list_of_plots == DummyPlot.instances
    assert DummyPlot.instances[0].calls == [("simple", "TEMPERATURE")]


def test_plot_button_runs_dashboard(monkeypatch):
    app = make_app(auto_refresh=False)
    monkeypatch.setattr(app_module, "PlotDashboard", DummyPlot)

    app_module.App._App__plot_button_event(app, 2)

    assert app.list_of_plots == DummyPlot.instances
    assert DummyPlot.instances[0].calls == [("simple", None)]
    assert app.selected_plot is None


def test_dashboard_focus_plot_does_not_change_selected_dropdown_parameter(
        monkeypatch):
    app = make_app(auto_refresh=False)
    monkeypatch.setattr(app_module, "PlotTime", DummyPlot)

    app_module.App.open_focus_plot(app, "PRESSURE")
    app_module.App._App__plot_button_event(app, 0)

    assert [plot.calls for plot in DummyPlot.instances] == [
        [("simple", "PRESSURE")],
        [("simple", "TEMPERATURE")],
    ]
    assert app._App__selected_info == "TEMPERATURE"


def test_plot_button_rejects_unknown_event():
    with pytest.raises(ValueError, match="Unknown plot event"):
        app_module.App._App__plot_button_event(make_app(), 3)


def test_plot_scale_updates_plots_and_preset_without_scaling_gui(monkeypatch):
    app = make_app()
    app.plot_scale_optionemenu = FakeWidget()
    calls = []

    monkeypatch.setattr(
        app_module,
        "apply_matplotlib_theme",
        lambda mode, scale: calls.append(("plots", mode, scale)),
    )

    app_module.App.change_plot_scale(app, "increase")

    assert app.plot_scale == 1.05
    assert app.plot_scale_optionemenu.value == "105%"
    assert calls == [("plots", "Light", 1.05)]

    app_module.App.change_plot_scale(app, "95%")
    assert app.plot_scale == 0.95
    assert app.plot_scale_optionemenu.value == "95%"

    app.plot_scale = 2.0
    assert app_module.App.change_plot_scale(app, "increase") is None


def test_plot_window_sizes_are_restored_and_remembered():
    app = make_app()
    app.preferences.plot_sizes["single"] = (12.0, 8.0)

    assert app_module.App.plot_size(app, "single", (11, 7)) == (12.0, 8.0)
    assert app_module.App.plot_size(app, "dashboard", (15, 9.5)) == (
        15,
        9.5,
    )

    app_module.App.remember_plot_size(app, "dashboard", (14.22, 8.88))
    assert app.preferences.plot_sizes["dashboard"] == (14.22, 8.88)
    assert app_module.App.remember_plot_size(
        app,
        "dashboard",
        (float("nan"), 8),
    ) is None

    with pytest.raises(ValueError, match="Unknown plot kind"):
        app_module.App.remember_plot_size(app, "other", (10, 8))


def test_preferences_restore_controls_valid_for_current_files():
    app = make_app(auto_refresh=True)
    app.info = ["TEMPERATURE", "PRESSURE"]
    app.preferences = UserPreferences(
        plot_scale=1.25,
        selected_parameter="PRESSURE",
        auto_refresh=False,
        plot_options=PlotOptions(
            mean=True,
            running_average=True,
            window_size="20",
            plot_main=True,
        ).to_mapping(),
    )
    app.plot_scale = 1.25
    app.mean = FakeFlag(False)
    app.median = FakeFlag(False)
    app.cummulative_average = FakeFlag(False)
    app.difference = FakeFlag(False)
    app.running_average = FakeFlag(False)
    app.plot_main_data = FakeFlag(False)
    app.window_size = FakeEntry("")
    app.info_optionmenu = FakeWidget()
    app.plot_scale_optionemenu = FakeWidget()

    app_module.App._App__restore_preferences(app)

    assert app.auto_refresh.value is False
    assert app.mean.value is True
    assert app.running_average.value is True
    assert app.plot_main_data.value is True
    assert app.window_size.value == "20"
    assert app._App__selected_info == "PRESSURE"
    assert app.info_optionmenu.value == "PRESSURE"
    assert app.plot_scale_optionemenu.value == "125%"


def test_preferences_capture_and_write_all_gui_controls(monkeypatch):
    app = make_app(auto_refresh=False)
    app.plot_scale = 1.5
    app._App__selected_info = "PRESSURE"
    app.mean = FakeFlag(True)
    app.median = FakeFlag(False)
    app.cummulative_average = FakeFlag(False)
    app.difference = FakeFlag(False)
    app.running_average = FakeFlag(True)
    app.plot_main_data = FakeFlag(True)
    app.window_size = FakeEntry("30")
    saved = []
    monkeypatch.setattr(
        app_module,
        "save_preferences",
        lambda user_preferences: saved.append(user_preferences.to_mapping())
        or True,
    )

    assert app_module.App._App__write_preferences(app) is True

    assert app.preferences.plot_scale == 1.5
    assert app.preferences.selected_parameter == "PRESSURE"
    assert app.preferences.auto_refresh is False
    assert app.preferences.plot_options["mean"] is True
    assert app.preferences.plot_options["running_average"] is True
    assert app.preferences.plot_options["window_size"] == "30"
    assert len(saved) == 1


def test_select_plot_syncs_plot_options_to_controls(monkeypatch):
    app = make_app()
    app.mean = FakeFlag(False)
    app.median = FakeFlag(False)
    app.cummulative_average = FakeFlag(False)
    app.difference = FakeFlag(False)
    app.running_average = FakeFlag(False)
    app.plot_main_data = FakeFlag(False)
    app.window_size = FakeEntry("")

    plot = SimpleNamespace(
        info_parameter="TEMPERATURE", plot_kind="time series",
        figure=SimpleNamespace(number=1),
        options=PlotOptions(
            mean=True,
            median=True,
            cummulative_average=True,
            difference=True,
            running_average=True,
            window_size="25",
            plot_main=True,
        ),
    )
    monkeypatch.setattr(app_module.plt, "get_fignums", lambda: [1])

    app_module.App.select_plot(app, plot)

    assert app.selected_plot is plot
    assert app.mean.value is True
    assert app.median.value is True
    assert app.cummulative_average.value is True
    assert app.difference.value is True
    assert app.running_average.value is True
    assert app.plot_main_data.value is True
    assert app.window_size.value == "25"
    assert app.window_size.state == "normal"


def test_statistics_controls_redraw_selected_plot(monkeypatch):
    app = make_app()
    app.mean = FakeFlag(True)
    app.median = FakeFlag(False)
    app.cummulative_average = FakeFlag(False)
    app.difference = FakeFlag(False)
    app.running_average = FakeFlag(True)
    app.plot_main_data = FakeFlag(False)
    app.window_size = FakeEntry("5")
    calls = []

    class SelectedPlot:
        figure = SimpleNamespace(number=1)

        def redraw(self, options=None):
            calls.append(options)

    app.selected_plot = SelectedPlot()
    monkeypatch.setattr(app_module.plt, "get_fignums", lambda: [1])

    app_module.App._App__statistics_control_event(app)

    assert len(calls) == 1
    assert calls[0].mean is True
    assert calls[0].running_average is True
    assert calls[0].window_size == "5"


def test_statistics_controls_do_not_force_no_data_for_active_difference(
        monkeypatch):
    app = make_app()
    app.mean = FakeFlag(False)
    app.median = FakeFlag(False)
    app.cummulative_average = FakeFlag(False)
    app.difference = FakeFlag(True)
    app.running_average = FakeFlag(False)
    app.plot_main_data = FakeFlag(False)
    app.window_size = FakeEntry("")
    calls = []

    class SelectedPlot:
        figure = SimpleNamespace(number=1)

        def redraw(self, options=None):
            calls.append(options)

    app.selected_plot = SelectedPlot()
    monkeypatch.setattr(app_module.plt, "get_fignums", lambda: [1])

    app_module.App._App__statistics_control_event(app)

    assert app.plot_main_data.value is False
    assert len(calls) == 1
    assert calls[0].difference is True
    assert calls[0].plot_main is False


def test_auto_refresh_control_starts_and_stops_file_watcher(monkeypatch):
    app = make_app(auto_refresh=True)
    status = FakeWidget()
    app.auto_refresh_status_label = status
    created_watchers = []

    class FakeWatcher:

        def __init__(self, filenames):
            self.filenames = filenames
            self.started = False
            self.stopped = False
            created_watchers.append(self)

        def start(self):
            self.started = True
            return True

        def stop(self):
            self.stopped = True

    monkeypatch.setattr(app_module, "FileChangeWatcher", FakeWatcher)

    app_module.App._App__auto_refresh_control_event(app)

    assert created_watchers[0].filenames == ["/tmp/md.en"]
    assert created_watchers[0].started is True
    assert status.configure_kwargs["text"] == "Watching for file changes"

    app.auto_refresh.set(False)
    app_module.App._App__auto_refresh_control_event(app)

    assert created_watchers[0].stopped is True
    assert app._App__file_watcher is None
    assert status.configure_kwargs["text"] == "Auto-refresh paused"


def test_auto_refresh_control_disables_toggle_when_watcher_unavailable(
        monkeypatch):
    app = make_app(auto_refresh=True)
    status = FakeWidget()
    app.auto_refresh_status_label = status

    class FakeWatcher:

        def __init__(self, filenames):
            pass

        def start(self):
            return False

    monkeypatch.setattr(app_module, "FileChangeWatcher", FakeWatcher)

    app_module.App._App__auto_refresh_control_event(app)

    assert app.auto_refresh.value is False
    assert status.configure_kwargs["text"] == "Auto-refresh unavailable"


def test_auto_refresh_control_reports_polling_fallback(monkeypatch):
    app = make_app(auto_refresh=True)
    status = FakeWidget()
    app.auto_refresh_status_label = status

    class FakeWatcher:
        mode = "polling"

        def __init__(self, filenames):
            pass

        def start(self):
            return True

    monkeypatch.setattr(app_module, "FileChangeWatcher", FakeWatcher)

    app_module.App._App__auto_refresh_control_event(app)

    assert status.configure_kwargs["text"] == (
        "Watching for file changes (polling)"
    )


def test_changed_files_are_read_once_for_all_plots(tmp_path, monkeypatch):
    app = make_app()
    paths = [tmp_path / name for name in ("first.en", "last.en")]
    rows = Path("examples/md-01.en").read_bytes().splitlines(keepends=True)
    for path in paths:
        path.write_bytes(b"".join(rows[:5]))
        shutil.copy("examples/md-01.info", path.with_suffix(".info"))
    app.reader = create_reader([str(path) for path in paths])
    read_file = app.reader._Reader__read_energy_file
    reads = []

    def record(filename):
        reads.append(Path(filename).name)
        return read_file(filename)

    monkeypatch.setattr(app.reader, "_Reader__read_energy_file", record)
    app.auto_refresh_status_label = FakeWidget()
    frames = []
    app.list_of_plots = [
        SimpleNamespace(figure=SimpleNamespace(number=n), redraw=lambda: frames.append(
            [len(energy.simulation_time) for energy in app.reader.energies]))
        for n in (1, 2)
    ]
    monkeypatch.setattr(app_module.plt, "get_fignums", lambda: [1, 2])
    watcher = app_module.FileChangeWatcher(paths)
    app._App__file_watcher = watcher

    def change(path, data):
        with path.open("ab") as output:
            output.write(data)
        for _ in range(2):
            watcher.notify(SimpleNamespace(src_path=str(path), is_directory=False))

    change(paths[0], rows[5])
    app._App__auto_refresh_plots()
    assert reads == ["first.en"]
    assert frames == [[6, 5], [6, 5]]
    assert "2 files · Last data update" in app.auto_refresh_status_label.configure_kwargs["text"]

    change(paths[0], rows[6])
    split = len(rows[5]) // 2
    change(paths[1], rows[5][:split])
    app._App__auto_refresh_plots()
    assert reads == ["first.en", "first.en"]
    assert frames[-2:] == [[7, 5], [7, 5]]
    assert "2 files · Last data update" in app.auto_refresh_status_label.configure_kwargs["text"]

    change(paths[1], rows[5][split:])
    app._App__auto_refresh_plots()
    assert reads == ["first.en", "first.en", "last.en"]
    assert frames[-2:] == [[7, 6], [7, 6]]
    app._App__auto_refresh_plots()
    assert len(reads) == 3
    assert len(frames) == 6


def test_missing_icon_font_switches_to_drawn_shapes(monkeypatch):
    monkeypatch.setattr(app_layout.ctk.DrawEngine, "preferred_drawing_method",
                        "font_shapes")
    monkeypatch.setattr(app_layout.tkinter_font, "families",
                        lambda root=None: ("DejaVu Sans",))

    app_layout.use_drawn_shapes_without_icon_font(object())

    assert app_layout.ctk.DrawEngine.preferred_drawing_method == "polygon_shapes"


def test_available_icon_font_keeps_font_shapes(monkeypatch):
    monkeypatch.setattr(app_layout.ctk.DrawEngine, "preferred_drawing_method",
                        "font_shapes")
    monkeypatch.setattr(app_layout.tkinter_font, "families",
                        lambda root=None: ("CustomTkinter_shapes_font",))

    app_layout.use_drawn_shapes_without_icon_font(object())

    assert app_layout.ctk.DrawEngine.preferred_drawing_method == "font_shapes"
