"""Choose the series a plot window draws: one per file or all joined."""

from dataclasses import dataclass

from ..dataset import ordered_dataset
from ..energy_access import (
    EnergySeries,
    axis_label,
    has_parameter,
    segments_are_separate,
    series,
)
from .labels import unique_path_labels
from .legend import MAX_DEFAULT_ENTRIES


@dataclass(frozen=True)
class SeriesGroup:
    """One drawn series with its legend label and color index."""

    label: str
    color_index: int
    series: EnergySeries
    energies: tuple


def joined_label(count):
    """Return the legend label of the joined series."""
    return f"{count} files joined"


def default_joined(energies):
    """Join many files by default when they follow each other in time."""
    return len(energies) > MAX_DEFAULT_ENTRIES and segments_are_separate(
        energies)


def initial_joined(app, energies):
    """Use the last Join files choice, else join many consecutive files."""
    choice = getattr(getattr(app, "preferences", None), "join_files", None)
    return choice if choice is not None else default_joined(energies)


def joined_changed(app, redraw, joined):
    """Redraw one window and remember the choice for new windows."""
    redraw()
    remember = getattr(app, "remember_join_files", None)
    if remember is not None:
        remember(joined)


def series_groups(filenames, energies, info_parameter, joined=False,
                  hidden=frozenset(), compare=False):
    """
    Return the series to draw for one parameter, skipping hidden files.

    Per-file lines are slices of the one ordered dataset; ``compare`` keeps
    each file on its own time axis for file-to-file comparisons.
    """
    labels = unique_path_labels(filenames)
    matching = [(index, energy) for index, energy in enumerate(energies)
                if index not in hidden and has_parameter(energy, info_parameter)]
    if compare:
        return [SeriesGroup(labels[index], index,
                            series(energy, info_parameter), (energy,))
                for index, energy in matching]
    if not matching:
        return []
    members = tuple(energy for _, energy in matching)
    dataset = ordered_dataset(list(members), info_parameter)
    if joined and len(matching) > 1:
        return [SeriesGroup(joined_label(len(members)), 0, dataset.series,
                            members)]
    return [SeriesGroup(labels[index], index, dataset.part_series(energy),
                        (energy,))
            for index, energy in matching]


def time_axis_label(energies, info_parameter, hidden=frozenset()):
    """Return the x label of the ordered dataset, else the files' own."""
    visible = [energy for index, energy in enumerate(energies)
               if index not in hidden]
    try:
        return ordered_dataset(visible, info_parameter).time_label
    except ValueError:
        return axis_label(energies[0])
