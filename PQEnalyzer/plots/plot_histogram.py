"""
Histogram/KDE plotting for PQ energy parameters.
"""
import numpy as np

from .._logging import get_logger
from .features import iter_histogram_guides
from .plot import Plot
from .theme import series_color


logger = get_logger(__name__)


KDE_GRID_POINTS = 1000
KDE_MIN_POINTS = 4097
KDE_MAX_POINTS = 2 ** 21
KDE_POINTS_PER_BANDWIDTH = 8
EXACT_KDE_LIMIT = 2000
EXACT_KDE_MAX_POINTS = 20000


def _calculate_kde_curve(data):
    """
    Return a Gaussian KDE (Scott bandwidth) sampled from min to max.

    The grid has at least 8 points per bandwidth, so narrow peaks are not
    missed when outliers stretch the range. Large inputs are linearly binned
    onto that grid and smoothed, which matches SciPy to well under 0.1 %.
    """

    data = np.asarray(data, dtype=float)
    data = data[np.isfinite(data)]
    low, high = data.min(), data.max()
    bandwidth = data.std(ddof=1) * data.size ** (-1 / 5)
    wanted = int(np.ceil(KDE_POINTS_PER_BANDWIDTH * (high - low) / bandwidth)) + 1
    if data.size <= EXACT_KDE_LIMIT or wanted > KDE_MAX_POINTS:
        from scipy.stats import gaussian_kde

        x = np.linspace(low, high,
                        min(max(KDE_GRID_POINTS, wanted), EXACT_KDE_MAX_POINTS))
        return x, gaussian_kde(data)(x)

    points = max(KDE_MIN_POINTS, wanted)
    grid = np.linspace(low, high, points)
    step = grid[1] - grid[0]
    position = (data - low) / step
    index = np.minimum(position.astype(np.int64), points - 2)
    weight = position - index
    counts = (np.bincount(index, 1 - weight, points)
              + np.bincount(index + 1, weight, points))
    half = int(np.ceil(5 * bandwidth / step))
    kernel = np.exp(-0.5 * (np.arange(-half, half + 1) * step / bandwidth) ** 2)
    smoothed = np.convolve(counts, kernel, mode="full")[half:half + points]
    return grid, smoothed / (data.size * bandwidth * np.sqrt(2 * np.pi))


class PlotHistogram(Plot):
    """
    Plot the kernel-density estimate of one ordered dataset.

    Attributes
    ----------
    app : App
        The main application object.

    """

    plot_kind = "histogram"
    joins_files = False

    def __init__(self, app):
        """
        Initialize a histogram plot window.

        Parameters
        ----------
        app : App
            The main application object.

        Returns
        -------
        None
        """

        self._kde_cache = {}
        super().__init__(app)

        return None

    def main_data(self, info_parameter: str) -> None:
        """
        Plot one KDE curve of the ordered dataset across visible files.

        Parameters
        ----------
        info_parameter : str
            The info parameter to plot.

        Returns
        -------
        None
        """

        for group in self.series_groups(info_parameter):
            cache_key = (tuple(id(energy) for energy in group.energies),
                         info_parameter)
            cached = self._kde_cache.get(cache_key)
            if cached is None or any(
                    old is not new
                    for old, new in zip(cached[0], group.energies)):
                data = group.series.values
                curve = (None if np.unique(data).size <= 1
                         else _calculate_kde_curve(data))
                self._kde_cache[cache_key] = (group.energies, curve)

            curve = self._kde_cache[cache_key][1]
            if curve is None:
                if np.size(group.series.values):
                    logger.warning("Data zero. No histogram available.")
                continue

            x, y = curve
            line = self.ax.plot(
                x,
                y,
                label=f"{group.label} KDE",
                color=series_color(
                    group.color_index,
                    getattr(self.app, "appearance_mode", None),
                ),
                linewidth=1.8,
                alpha=0.95,
                zorder=3,
                gid=group.label,
            )[0]
            self.ax.fill_between(
                x,
                y,
                color=line.get_color(),
                alpha=0.12,
                linewidth=0,
                zorder=2,
            )

        return None

    def invalidate_data_cache(self) -> None:
        """
        Drop KDE curves of files that were re-read.
        """

        current = {id(energy): energy for energy in self.reader.energies}
        self._kde_cache = {
            key: value for key, value in self._kde_cache.items()
            if all(current.get(id(energy)) is energy for energy in value[0])
        }

    def labels(self, info_parameter: str) -> None:
        """
        Set histogram labels and legend.

        Parameters
        ----------
        info_parameter : str
            The info parameter to set the labels of the plot frame.

        Returns
        -------
        None
        """

        self.style_single_plot(
            title=f"{info_parameter} distribution",
            xlabel=self.parameter_axis_label(info_parameter),
            ylabel="Density",
        )
        self.ax.margins(x=0.04, y=0.12)
        self.ax.set_ylim(bottom=0)

        _, labels = self.ax.get_legend_handles_labels()
        if not labels:
            logger.warning("No data to plot.")
        else:
            self.show_legend(loc="best", ncol=min(3, len(labels)))

        return None

    def statistics(self, info_parameter: str) -> None:
        """
        Plot enabled mean and median guide lines.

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

        for guide in iter_histogram_guides(
            self.visible_energies(),
            info_parameter,
            self.options,
        ):
            style = guide.feature.matplotlib_style.copy()
            style["linewidth"] = max(style["linewidth"], 1.35)
            style["zorder"] = 4
            self.ax.axvline(
                guide.value,
                label=guide.label,
                **style,
            )

        return None
