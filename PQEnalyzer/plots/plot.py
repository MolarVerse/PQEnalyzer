"""
Base plotting workflow for GUI-backed matplotlib plots.
"""
import signal
from abc import abstractmethod, ABCMeta
import matplotlib.pyplot as plt
import matplotlib.animation as animation

from .._logging import get_logger
from ..energy_access import parameter_unit_for_energies, simulation_time
from ..preferences import plot_scale_action
from .features import PLOT_FEATURES
from .labels import parameter_label
from .join import JoinControl
from .legend import LegendControl
from .line_picker import LinePicker
from .options import PlotOptions
from .series_groups import initial_joined, joined_changed, series_groups
from .thinning import thin_lines
from .view_keeper import ViewKeeper
from .theme import (
    apply_figure_theme,
    apply_matplotlib_theme,
    palette_for_appearance_mode,
)


logger = get_logger(__name__)
SINGLE_PLOT_FIGURE_SIZE = (11, 7)
FOCUSED_RESIZE_DEBOUNCE_MS = 60


class Plot(metaclass=ABCMeta):
    """
    Shared lifecycle for time-series and histogram plot windows.

    Subclasses provide the concrete main-data, statistics and label rendering.
    This base class owns refresh/follow behavior and reads plot options from
    the active App instance before each render.

    Attributes
    ----------
    app : App
        The main application object.

    Methods
    -------
    simple(info_parameter)
        Render a static plot for the selected parameter.
    follow(info_parameter, interval)
        Refresh the plot at a fixed interval in seconds.
    refresh()
        Re-read the latest data and redraw an existing plot.
    """

    joins_files = True

    def __init__(self, app):
        """
        Initialize shared plot state and create the matplotlib axes.

        Parameters
        ----------
        app : App
            The main application object.

        Returns
        -------
        None
        """

        self.app = app
        self.reader = app.reader
        self.options = PlotOptions.from_app(app)
        self._layout_signature = None
        self._resize_after_id = None

        # read parameters from the app
        self.get_app_parameters()

        # create the plot
        self.palette = apply_matplotlib_theme(
            getattr(self.app, "appearance_mode", None),
            getattr(self.app, "plot_scale", 1.0),
        )
        figure_size = (
            self.app.plot_size("single", SINGLE_PLOT_FIGURE_SIZE)
            if hasattr(self.app, "plot_size")
            else SINGLE_PLOT_FIGURE_SIZE
        )
        self.figure = plt.figure(figsize=figure_size)
        self.legend_control = LegendControl(self.figure)
        self.join_control = (
            JoinControl(
                self.figure, initial_joined(self.app, self.reader.energies),
                lambda: joined_changed(self.app, self.redraw,
                                       self.join_control.joined))
            if self.joins_files and len(self.reader.filenames) > 1
            else None)
        self.line_picker = LinePicker(
            self.figure, getattr(self.app, "appearance_mode", None))
        self.view_keeper = ViewKeeper(self.figure)
        self.ax = self.figure.add_subplot(111)
        self.apply_theme()
        self.figure.canvas.mpl_connect("button_press_event",
                                       self.__select_plot)
        self.figure.canvas.mpl_connect(
            "key_press_event",
            self.__key_press_event,
        )
        self.figure.canvas.mpl_connect(
            "resize_event",
            self.__resize_event,
        )

        self.figure.canvas.mpl_connect("close_event", self.__close_plot)

        # set the signal handler
        signal.signal(
            signal.SIGINT,
            lambda signal, frame: self.signal_handler(signal, frame),
        )

    def signal_handler(self, signal, frame):
        """
        Close plot and application windows after SIGINT.

        Parameters
        ----------
        signal : int
            The signal to handle.
        frame : int
            The frame to handle.

        Returns
        -------
        None
        """

        plt.close("all")
        self.app.destroy()

    def get_app_parameters(self):
        """
        Copy the current plotting options from the App widgets.

        Returns
        -------
        None
        """

        for feature in PLOT_FEATURES:
            setattr(
                self,
                feature.option_attribute,
                getattr(self.options, feature.option_attribute),
            )
        self.window_size = self.options.window_size

        self.plot_main = self.options.plot_main

        return None

    def simple(self, info_parameter: str) -> None:
        """
        Render a static plot for one info parameter.

        Main data is plotted unless the "Hide Raw Data" option is selected.
        Enabled statistics are overlaid by the subclass implementation.

        Parameters
        ----------
        info_parameter : str
            The info parameter to plot.

        Returns
        -------
        None
        """

        self.info_parameter = info_parameter
        self.app.select_plot(self)

        # if button is not checked, plot main data
        self.plot_data()

        plt.show()

    def follow(self, info_parameter: str, interval: float = 1.0) -> None:
        """
        Render a live plot and refresh it at the configured interval.

        Parameters
        ----------
        info_parameter : str
            The info parameter to plot.
        interval : int, optional
            The interval at which the plot is updated, in seconds.

        Returns
        -------
        None
        """

        self.info_parameter = info_parameter
        self.app.select_plot(self)

        def update(frame):
            try:
                self.reader.read_last()
            except Exception as error:  # pylint: disable=broad-exception-caught
                logger.warning("Plot refresh skipped: %s", error)
                return []

            self.invalidate_data_cache()
            self.ax.clear()
            self.apply_theme()
            self.plot_data()
            return []

        self.ani = animation.FuncAnimation(
            self.figure,
            update,
            blit=True,
            interval=interval * 1000,
            cache_frame_data=False,
        )

        plt.show()

    def refresh(self, show=True) -> None:
        """
        Refresh an existing plot with the latest file contents and options.

        Returns
        -------
        None
        """

        try:
            self.reader.read_last()
        except Exception as error:  # pylint: disable=broad-exception-caught
            logger.warning("Plot refresh skipped: %s", error)
            return None

        self.invalidate_data_cache()
        self.redraw()

        # Show the plot
        if show:
            plt.show()

    def redraw(self, options=None) -> None:
        """
        Redraw an existing plot without reading new file contents.
        """

        if options is not None:
            self.options = options

        # Get the new parameters
        self.get_app_parameters()

        # Clear the plot
        self.view_keeper.start()
        self.ax.clear()
        self.apply_theme()

        # Plot the data
        self.plot_data()

        self.figure.canvas.draw_idle()

    def __select_plot(self, event):
        """
        Select this plot so GUI controls edit its options.
        """

        if getattr(event, "inaxes", None) is not self.ax:
            return

        self.app.select_plot(self)

    def __close_plot(self, _event):
        forget_plot = getattr(self.app, "forget_plot", None)
        if forget_plot is not None:
            forget_plot(self)
        elif getattr(self.app, "selected_plot", None) is self:
            self.app.select_plot(None)

    def __key_press_event(self, event):
        """
        Apply plot typography scaling from a focused plot window.
        """

        action = plot_scale_action(getattr(event, "key", None))
        if action is not None and hasattr(self.app, "change_plot_scale"):
            self.app.change_plot_scale(action)

    def __resize_event(self, event):
        """
        Remember the new size and coalesce expensive layout work.
        """

        if hasattr(self.app, "remember_plot_size"):
            self.app.remember_plot_size(
                "single",
                self.figure.get_size_inches(),
            )

        schedule = getattr(self.app, "after", None)
        cancel = getattr(self.app, "after_cancel", None)
        if not callable(schedule) or not callable(cancel):
            self.__apply_pending_resize()
            return

        if self._resize_after_id is not None:
            cancel(self._resize_after_id)
        self._resize_after_id = schedule(
            FOCUSED_RESIZE_DEBOUNCE_MS,
            self.__apply_pending_resize,
        )

    def __apply_pending_resize(self):
        """
        Refit the focused plot after the native resize burst settles.
        """

        self._resize_after_id = None
        if self.figure.number not in plt.get_fignums():
            return

        self.__fit_layout(force=True)
        self.figure.canvas.draw_idle()

    def __fit_layout(self, force=False):
        """
        Refit labels only when plot geometry or typography can change.
        """

        signature = (
            type(self),
            getattr(self, "info_parameter", None),
            getattr(self.app, "plot_scale", 1.0),
            tuple(str(filename) for filename in self.reader.filenames),
        )
        if not force and signature == self._layout_signature:
            return

        self.figure.tight_layout(pad=2.0)
        self._layout_signature = signature

    def plot_data(self) -> None:
        """
        Render main data, enabled statistics and plot labels.

        Returns
        -------
        None
        """

        if not self.plot_main:
            self.main_data(self.info_parameter)

        self.statistics(self.info_parameter)
        thin_lines(self.ax)

        self.labels(self.info_parameter)
        self.line_picker.arm()
        visible = self.visible_energies()
        if self.reader.energies and not visible:
            self.show_note("All files hidden")
        elif not any(len(simulation_time(energy)) for energy in visible):
            self.show_note("Waiting for data")
        self.legend_control.attach(self.ax.get_legend())
        self.apply_theme()
        self.__fit_layout()
        self.view_keeper.finish({"main": self.ax})

        return None

    def invalidate_data_cache(self) -> None:
        """
        Discard subclass rendering caches after the reader changes.
        """

        return None

    def show_legend(self, **kwargs) -> bool:
        """
        Draw a consistently styled legend when plotted labels exist.
        """

        _, labels = self.ax.get_legend_handles_labels()
        if not labels:
            return False

        legend_options = {
            "fontsize": "medium",
            "frameon": True,
        }
        legend_options.update(kwargs)
        self.ax.legend(**legend_options)
        return True

    def series_groups(self, info_parameter: str, compare=False) -> list:
        """
        Return the series this window draws, joined or one per file.
        """

        joined = self.join_control is None or self.join_control.joined
        return series_groups(self.reader.filenames, self.reader.energies,
                             info_parameter, joined,
                             getattr(self.app, "hidden_files", frozenset()),
                             compare)

    def visible_energies(self) -> list:
        """
        Return the energies of files that are not hidden.
        """

        hidden = getattr(self.app, "hidden_files", frozenset())
        return [energy for index, energy in enumerate(self.reader.energies)
                if index not in hidden]

    def show_note(self, message: str) -> None:
        """
        Show a short message in the lower-left corner of the plot.
        """

        palette = palette_for_appearance_mode(
            getattr(self.app, "appearance_mode", None))
        self.ax.text(
            0.01, 0.01, message,
            transform=self.ax.transAxes,
            ha="left", va="bottom",
            color=palette["warning.color"],
            fontsize="small",
            zorder=6,
        )

    def parameter_axis_label(self, info_parameter: str) -> str:
        """
        Return a parameter label including the reader-reported unit.
        """

        unit = parameter_unit_for_energies(
            self.reader.energies,
            info_parameter,
        )
        return parameter_label(info_parameter, unit)

    def style_single_plot(
        self,
        *,
        title: str,
        xlabel: str,
        ylabel: str,
    ) -> None:
        """
        Apply shared single-plot labels and framing.
        """

        self.set_window_title(title)
        self.ax.set_title(title, loc="left", pad=10)
        self.ax.set_xlabel(xlabel)
        self.ax.set_ylabel(ylabel)
        self.ax.ticklabel_format(axis="both", style="sci")
        self.ax.margins(x=0.02, y=0.08)

    def set_window_title(self, title: str) -> None:
        """
        Name the native matplotlib window when the backend supports it.
        """

        manager = getattr(self.figure.canvas, "manager", None)
        if manager is not None and hasattr(manager, "set_window_title"):
            manager.set_window_title(f"PQEnalyzer - {title}")

    def apply_theme(self) -> None:
        """
        Apply the active application appearance mode to this plot.
        """

        self.palette = apply_figure_theme(
            self.figure,
            self.ax,
            getattr(self.app, "appearance_mode", None),
            getattr(self.app, "plot_scale", 1.0),
        )

    @abstractmethod
    def main_data(self, info_parameter: str):
        """
        Plot raw parameter data on the matplotlib axes.

        Parameters
        ----------
        info_parameter : str
            The info parameter to plot.

        Raises
        ------
        NotImplementedError
            If the method is not implemented in the subclass.
        """
        raise NotImplementedError

    @abstractmethod
    def labels(self, info_parameter: str):
        """
        Set axis labels and legend for the plot.

        Parameters
        ----------
        info_parameter : str
            The info parameter to set the labels of the plot frame.

        Raises
        ------
        NotImplementedError
            If the method is not implemented in the subclass.
        """
        raise NotImplementedError

    @abstractmethod
    def statistics(self, info_parameter: str):
        """
        Plot enabled statistic overlays for the selected parameter.

        Parameters
        ----------
        info_parameter : str
            The info parameter to calculate the statistics of.

        Raises
        ------
        NotImplementedError
            If the method is not implemented in the subclass.
        """
        raise NotImplementedError
