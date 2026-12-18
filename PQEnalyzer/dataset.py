"""
One ordered dataset per parameter, shared by desktop and browser views.

Every analysis of several files uses the same policy: files that expose the
parameter are joined in time order (command-line order when their time ranges
overlap), and the joined axis keeps physical time only while it strictly
increases. After a restart the axis counts samples instead, so raw lines,
distributions and statistics see the same values in the same order.
"""

from dataclasses import dataclass

import numpy as np

from .energy_access import (
    EnergySeries,
    axis_label,
    energies_with_parameter,
    parameter_unit,
    parameter_values,
    simulation_time,
    time_ordered_segments,
)


SAMPLE_AXIS_LABEL = "Sample"


@dataclass(frozen=True)
class FilePart:
    """Where one file's rows sit inside an ordered dataset."""

    energy: object
    start: int
    stop: int


@dataclass(frozen=True)
class OrderedDataset:
    """
    One parameter across files as a single ordered sequence.

    ``time`` is the plotted axis: ordered physical time, or sample numbers
    starting at 1 when the joined time is not strictly increasing.
    """

    parameter: str
    unit: str
    time: np.ndarray
    values: np.ndarray
    time_label: str
    time_unit: str
    parts: tuple

    @property
    def series(self) -> EnergySeries:
        """Return the whole dataset as one series."""
        return EnergySeries(self.time, self.values, self.parameter, self.unit)

    def part_series(self, energy) -> EnergySeries | None:
        """Return one file's slice of the ordered dataset, else ``None``."""
        for part in self.parts:
            if part.energy is energy:
                return EnergySeries(self.time[part.start:part.stop],
                                    self.values[part.start:part.stop],
                                    self.parameter, self.unit)
        return None


def time_unit(energies: list) -> str:
    """Return the simulation-time unit, or an empty string when unknown."""
    for energy in energies:
        unit = getattr(energy, "simulation_time_unit", None)
        if unit:
            return unit
        unit = getattr(energy, "units", {}).get("SIMULATION-TIME")
        if unit:
            return unit
    return ""


def ordered_axis(time, label: str, unit: str):
    """
    Keep ordered physical time; use sample position after a restart.

    Two observations cannot share one x value in an ordered sequence, so
    overlapping or restarted time counters switch to sample numbers.
    """
    ordered = np.asarray(time, dtype=float)
    if np.all(np.isfinite(ordered)) and np.all(np.diff(ordered) > 0):
        return ordered, label, unit
    return (np.arange(1, ordered.size + 1, dtype=float),
            SAMPLE_AXIS_LABEL, "")


def ordered_dataset(energies: list, parameter: str) -> OrderedDataset:
    """
    Return the files that expose ``parameter`` as one ordered dataset.

    Raises ``ValueError`` when no file exposes the parameter.
    """
    matching = time_ordered_segments(
        energies_with_parameter(energies, parameter))
    if not matching:
        raise ValueError(
            f"Parameter {parameter} is not present in any input file.")

    times, values, parts = [], [], []
    offset = 0
    for energy in matching:
        file_values = np.asarray(parameter_values(energy, parameter))
        times.append(np.asarray(simulation_time(energy)))
        values.append(file_values)
        parts.append(FilePart(energy, offset, offset + file_values.size))
        offset += file_values.size

    time, label, unit = ordered_axis(
        np.concatenate(times), axis_label(matching[0]), time_unit(matching))
    return OrderedDataset(
        parameter=parameter,
        unit=parameter_unit(matching[0], parameter),
        time=time,
        values=np.concatenate(values),
        time_label=label,
        time_unit=unit,
        parts=tuple(parts),
    )
