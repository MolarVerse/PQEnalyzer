"""
Time-series plotting for PQ energy parameters.
"""

from ..energy_access import (
    axis_label,
    parameter_unit,
    parameter_unit_for_energies,
)
from .._logging import get_logger
from .features import iter_time_series_overlays, overlay_reason
from .plot import Plot
from .series_groups import time_axis_label
from .theme import series_color
from .value_readout import latest_value_label


logger = get_logger(__name__)


class PlotTime(Plot):
    """
    Plot selected energy parameters against simulation time.

    Attributes
    ----------
    app : App
        The main application object.
    """

    plot_kind = "time series"

    def __init__(self, app):
        """
        Initialize a time-series plot window.

        Parameters
        ----------
        app : App
            The main application object.

        Returns
        -------
        None
        """

        super().__init__(app)

        return None

    def main_data(self, info_parameter: str) -> None:
        """
        Plot the ordered dataset, joined or colored by file.

        Difference (1 - 2) compares the files on their own time axes.

        Parameters
        ----------
        info_parameter : str
            The info parameter to plot.

        Returns
        -------
        None
        """

        for group in self.series_groups(info_parameter,
                                        compare=self.options.difference):
            unit = parameter_unit(group.energies[0], info_parameter)
            self.ax.plot(
                group.series.time,
                group.series.values,
                label=latest_value_label(group.label, group.series.values,
                                         unit),
                color=series_color(
                    group.color_index,
                    getattr(self.app, "appearance_mode", None),
                ),
                linewidth=1.6,
                alpha=0.92,
                zorder=2,
                gid=group.label,
            )

    def labels(self, info_parameter: str) -> None:
        """
        Set time-series labels and legend.

        Parameters
        ----------
        info_parameter : str
            The info parameter to set the labels of the plot frame.

        Returns
        -------
        None
        """

        self.style_single_plot(
            title=f"{info_parameter} time series",
            xlabel=(axis_label(self.reader.energies[0])
                    if self.options.difference
                    else time_axis_label(
                        self.reader.energies, info_parameter,
                        getattr(self.app, "hidden_files", frozenset()))),
            ylabel=self.parameter_axis_label(info_parameter),
        )

        if not self.show_legend(
            loc="best",
            framealpha=0.82,
            borderpad=0.35,
            labelspacing=0.28,
            handlelength=1.8,
        ):
            logger.warning("No data to plot.")

        return None

    def statistics(self, info_parameter: str) -> None:
        """
        Plot enabled statistic overlays for the selected time series.

        Parameters
        ----------
        info_parameter : str
            The info parameter to calculate the statistics of.

        Returns
        -------
        None
        """

        if not self.visible_energies():
            return None

        try:
            unit = parameter_unit_for_energies(
                self.reader.energies,
                info_parameter,
            )
            for overlay in iter_time_series_overlays(
                self.visible_energies(),
                info_parameter,
                self.options,
                window_policy="fit",
            ):
                self.ax.plot(
                    overlay.time,
                    overlay.values,
                    label=latest_value_label(overlay.label, overlay.values,
                                             unit),
                    **overlay.feature.matplotlib_style,
                )
        except ValueError as error:
            logger.warning("%s", error)
            self.show_note(f"Not drawn: {overlay_reason(error)}")

        return None
