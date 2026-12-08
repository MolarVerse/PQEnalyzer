"""Choose the series a plot window draws: one per file or all joined."""

from dataclasses import dataclass

from ..energy_access import (
    EnergySeries,
    concatenate_series,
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


def series_groups(filenames, energies, info_parameter, joined=False,
                  hidden=frozenset()):
    """Return the series to draw for one parameter, skipping hidden files."""
    labels = unique_path_labels(filenames)
    matching = [(index, energy) for index, energy in enumerate(energies)
                if index not in hidden and has_parameter(energy, info_parameter)]
    if joined and len(matching) > 1:
        members = tuple(energy for _, energy in matching)
        return [SeriesGroup(joined_label(len(members)), 0,
                            concatenate_series(list(members), info_parameter),
                            members)]
    return [SeriesGroup(labels[index], index, series(energy, info_parameter),
                        (energy,))
            for index, energy in matching]
