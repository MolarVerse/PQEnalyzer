import numpy as np
import pytest

from PQEnalyzer.dataset import (
    SAMPLE_AXIS_LABEL,
    ordered_axis,
    ordered_dataset,
    time_unit,
)


class FakeEnergy:

    def __init__(self, values, time=None, unit="K", time_unit="fs"):
        if time is None:
            time = np.arange(1, len(values) + 1)
        self.info = {"SIMULATION-TIME": 0, "TEMPERATURE": 1}
        self.units = {"SIMULATION-TIME": time_unit, "TEMPERATURE": unit}
        self.data = {1: np.array(values, dtype=float)}
        self.simulation_time = np.array(time, dtype=float)
        self.temperature = self.data[1]


class OtherEnergy:

    def __init__(self):
        self.info = {"SIMULATION-TIME": 0, "PRESSURE": 1}
        self.units = {"SIMULATION-TIME": "fs", "PRESSURE": "bar"}
        self.data = {1: np.array([1.0, 2.0])}
        self.simulation_time = np.array([1.0, 2.0])


def test_restarted_runs_form_one_continuous_sequence():
    first = FakeEnergy([300, 301, 302], time=[0, 1, 2])
    second = FakeEnergy([303, 304], time=[0, 1])

    dataset = ordered_dataset([first, second], "TEMPERATURE")

    np.testing.assert_array_equal(dataset.time, [1, 2, 3, 4, 5])
    np.testing.assert_array_equal(dataset.values, [300, 301, 302, 303, 304])
    assert (dataset.time_label, dataset.time_unit) == (SAMPLE_AXIS_LABEL, "")
    np.testing.assert_array_equal(dataset.part_series(second).time, [4, 5])
    np.testing.assert_array_equal(dataset.part_series(second).values,
                                  [303, 304])


def test_separate_runs_keep_physical_time_in_time_order():
    early = FakeEnergy([1, 2], time=[1, 2])
    late = FakeEnergy([3, 4], time=[3, 4])

    dataset = ordered_dataset([late, early], "TEMPERATURE")

    np.testing.assert_array_equal(dataset.time, [1, 2, 3, 4])
    np.testing.assert_array_equal(dataset.values, [1, 2, 3, 4])
    assert (dataset.time_label, dataset.time_unit) == ("Simulation Time", "fs")
    assert [part.energy for part in dataset.parts] == [early, late]


def test_single_file_keeps_axis_unit_and_non_finite_values():
    energy = FakeEnergy([1, np.nan, np.inf], time_unit="step")

    dataset = ordered_dataset([energy], "TEMPERATURE")

    np.testing.assert_array_equal(dataset.time, [1, 2, 3])
    np.testing.assert_array_equal(dataset.values, [1, np.nan, np.inf])
    assert dataset.time_label == "Simulation Step"
    assert dataset.time_unit == "step"
    assert dataset.unit == "K"
    assert dataset.series.label == "TEMPERATURE"


def test_files_without_the_parameter_are_skipped():
    energy = FakeEnergy([1, 2])
    other = OtherEnergy()

    dataset = ordered_dataset([other, energy], "TEMPERATURE")

    assert [part.energy for part in dataset.parts] == [energy]
    assert dataset.part_series(other) is None
    with pytest.raises(ValueError, match="not present in any input file"):
        ordered_dataset([other], "TEMPERATURE")


def test_non_finite_time_uses_sample_axis():
    time, label, unit = ordered_axis([0.0, np.nan, 2.0], "Simulation Time",
                                     "fs")

    np.testing.assert_array_equal(time, [1, 2, 3])
    assert (label, unit) == (SAMPLE_AXIS_LABEL, "")


def test_time_unit_prefers_reader_attribute_then_units():
    energy = FakeEnergy([1])
    assert time_unit([energy]) == "fs"
    energy.simulation_time_unit = "ps"
    assert time_unit([energy]) == "ps"
    energy.simulation_time_unit, energy.units = None, {}
    assert time_unit([energy]) == ""
