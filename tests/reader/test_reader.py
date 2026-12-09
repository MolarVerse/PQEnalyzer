import os
import shutil

import numpy as np

import pytest

from PQAnalysis.traj import MDEngineFormat
from PQAnalysis.physical_data import EnergyError

from PQEnalyzer.readers import Reader


class TestReader:
    """
    Test the read_energy_files function.
    """

    @pytest.mark.parametrize("example_dir", ["tests/data/"], indirect=False)
    def test__init__(self, example_dir):
        assert os.path.exists(example_dir + "md-01.en")
        assert os.path.exists(example_dir + "md-02.en")
        assert os.path.exists(example_dir + "md-03.en")
        assert os.path.exists(example_dir + "md-01.info")
        assert os.path.exists(example_dir + "md-02.info")
        assert os.path.exists(example_dir + "md-03.info")

        assert os.path.isfile(example_dir + "empty.en")
        assert os.path.isfile(example_dir + "empty.info")

    @pytest.mark.parametrize("example_dir", ["tests/data/"], indirect=False)
    def test_single_input(self, example_dir):
        list_filenames = [example_dir + "md-01.en"]

        reader = Reader(list_filenames, MDEngineFormat.PQ)
        assert len(reader.energies) == 1
        energy = reader.energies[0]
        assert len(energy.info) == 10

    @pytest.mark.parametrize("example_dir", ["tests/data/"], indirect=False)
    def test_single_column_pq_info_file(self, example_dir):
        list_filenames = [example_dir + "single-column-output.en"]

        reader = Reader(list_filenames, MDEngineFormat.PQ)

        assert len(reader.energies) == 1
        energy = reader.energies[0]
        assert len(energy.info) == 13
        assert energy.info["N(SM-MOL)"] == 10
        assert energy.units["N(SM-MOL)"] == "-"
        assert energy.info["MOMENTUM"] == 11
        assert energy.info["LOOPTIME"] == 12
        assert energy.data[energy.info["N(SM-MOL)"]][0] == 0

    @pytest.mark.parametrize("example_dir", ["tests/data/"], indirect=False)
    def test_multiple_inputs(self, example_dir):
        list_filenames = [example_dir + "md-02.en", example_dir + "md-03.en"]

        energy_files = Reader(list_filenames, MDEngineFormat.PQ).energies
        assert len(energy_files) == 2
        energy = energy_files[0]
        assert len(energy.info) == 12
        energy = energy_files[1]
        assert len(energy.info) == 12

    @pytest.mark.parametrize("example_dir", ["tests/data/"], indirect=False)
    def test_multiple_input_with_missing_parameters(self, example_dir):
        list_filenames = [example_dir + "md-01.en", example_dir + "md-02.en"]

        energy_files = Reader(list_filenames, MDEngineFormat.PQ).energies

        assert "VOLUME" not in energy_files[0].info
        assert "DENSITY" not in energy_files[0].info
        assert "VOLUME" in energy_files[1].info
        assert "DENSITY" in energy_files[1].info

    @pytest.mark.parametrize("example_dir", ["tests/data/"], indirect=False)
    def test_multiple_input_with_different_parameters(self, tmp_path,
                                                      example_dir):
        reference = tmp_path / "reference"
        changed = tmp_path / "changed"
        shutil.copyfile(example_dir + "md-02.en", reference.with_suffix(".en"))
        shutil.copyfile(example_dir + "md-02.info",
                        reference.with_suffix(".info"))
        shutil.copyfile(example_dir + "md-02.en", changed.with_suffix(".en"))

        changed_info = (reference.with_suffix(".info").read_text().replace(
            "VOLUME", "BOX-VOLUME", 1))
        changed.with_suffix(".info").write_text(changed_info)

        energy_files = Reader(
            [
                str(reference.with_suffix(".en")),
                str(changed.with_suffix(".en")),
            ],
            MDEngineFormat.PQ,
        ).energies

        assert "VOLUME" in energy_files[0].info
        assert "BOX-VOLUME" in energy_files[1].info

    @pytest.mark.parametrize("example_dir", ["tests/data/"], indirect=False)
    def test_multiple_input_with_different_units(self, tmp_path, example_dir):
        reference = tmp_path / "reference"
        changed = tmp_path / "changed"
        shutil.copyfile(example_dir + "md-02.en", reference.with_suffix(".en"))
        shutil.copyfile(example_dir + "md-02.info",
                        reference.with_suffix(".info"))
        shutil.copyfile(example_dir + "md-02.en", changed.with_suffix(".en"))

        changed_info = (reference.with_suffix(".info").read_text().replace(
            "A^3", "nm^3", 1))
        changed.with_suffix(".info").write_text(changed_info)

        with pytest.raises(ValueError, match="same units"):
            Reader(
                [
                    str(reference.with_suffix(".en")),
                    str(changed.with_suffix(".en")),
                ],
                MDEngineFormat.PQ,
            )

    def test_empty_input(self):
        list_filenames = []

        with pytest.raises(ValueError):
            Reader(list_filenames, MDEngineFormat.PQ)

    @pytest.mark.parametrize("example_dir", ["tests/data/"], indirect=False)
    def test_empty_file_without_columns(self, example_dir):
        list_filenames = [example_dir + "empty.en"]

        with pytest.raises(EnergyError):
            Reader(list_filenames, MDEngineFormat.PQ)

    @pytest.mark.parametrize("example_dir", ["tests/data/"], indirect=False)
    def test_read_last(self, example_dir, tmp_path):
        last = tmp_path / "md-03.en"
        shutil.copy(example_dir + "md-03.en", last)
        shutil.copy(example_dir + "md-03.info", tmp_path / "md-03.info")
        reader = Reader([example_dir + "md-02.en", str(last)],
                        MDEngineFormat.PQ)
        energy1, energy2 = reader.energies

        reader.read_last()
        assert reader.energies == [energy1, energy2]

        row = last.read_text().splitlines()[-1]
        with open(last, "a", encoding="utf-8") as handle:
            handle.write(row + "\n")
        reader.read_last()
        assert reader.energies[0] is energy1
        assert reader.energies[1].data.shape[1] == energy2.data.shape[1] + 1

    @pytest.mark.parametrize("example_dir", ["tests/data/"], indirect=False)
    def test_read_last_rejects_incompatible_refresh(self, tmp_path,
                                                    example_dir):
        reference = tmp_path / "reference"
        changed = tmp_path / "changed"
        shutil.copyfile(example_dir + "md-02.en", reference.with_suffix(".en"))
        shutil.copyfile(example_dir + "md-02.info",
                        reference.with_suffix(".info"))
        shutil.copyfile(example_dir + "md-02.en", changed.with_suffix(".en"))
        shutil.copyfile(example_dir + "md-02.info",
                        changed.with_suffix(".info"))

        reader = Reader(
            [
                str(reference.with_suffix(".en")),
                str(changed.with_suffix(".en")),
            ],
            MDEngineFormat.PQ,
        )

        changed_info = (changed.with_suffix(".info").read_text().replace(
            "A^3", "nm^3", 1))
        changed.with_suffix(".info").write_text(changed_info)

        with pytest.raises(ValueError, match="same units"):
            reader.read_last()


def test_read_changed_skips_only_the_unreadable_file(tmp_path):
    from pathlib import Path

    paths = [tmp_path / name for name in ("good.en", "bad.en")]
    rows = Path("tests/data/md-01.en").read_text().splitlines(keepends=True)
    for path in paths:
        path.write_text("".join(rows[:3]))
        shutil.copy("tests/data/md-01.info", path.with_suffix(".info"))
    reader = Reader([str(path) for path in paths], MDEngineFormat.PQ)
    old_bad = reader.energies[1]

    paths[0].write_text("".join(rows[:4]))
    paths[1].write_text("".join(rows[:3]) + "1 2 3\n")
    failed = reader.read_changed({path.resolve() for path in paths})

    assert set(failed) == {paths[1].resolve()}
    assert len(reader.energies[0].simulation_time) == 4
    assert reader.energies[1] is old_bad


def test_empty_energy_file_waits_for_rows(tmp_path):
    empty = tmp_path / "started.en"
    empty.write_text("")
    shutil.copy("tests/data/md-01.info", tmp_path / "started.info")

    reader = Reader(["tests/data/md-01.en", str(empty)], MDEngineFormat.PQ)

    assert reader.energies[1].temperature.size == 0
    assert list(reader.energies[1].info) == list(reader.energies[0].info)
    assert reader.energies[1].units == reader.energies[0].units


def _numbered_rows(count):
    from pathlib import Path

    base = Path("tests/data/md-03.en").read_text().splitlines()
    return [" ".join([str(index + 1), *base[index % len(base)].split()[1:]])
            + "\n" for index in range(count)]


@pytest.mark.parametrize("header", ["", "# timestep = 1000 fs\n"])
def test_appended_rows_match_a_full_read(tmp_path, header):
    rows = _numbered_rows(30)
    growing = tmp_path / "growing.en"
    growing.write_text(header + "".join(rows[:10]))
    shutil.copy("tests/data/md-03.info", tmp_path / "growing.info")
    reader = Reader([str(growing)], MDEngineFormat.PQ)

    with open(growing, "a", encoding="utf-8") as handle:
        handle.write("".join(rows[10:20]) + rows[20][:8])
    reader.read_changed({growing.resolve()})
    with open(growing, "a", encoding="utf-8") as handle:
        handle.write(rows[20][8:])
    reader.read_changed({growing.resolve()})

    full = Reader([str(growing)], MDEngineFormat.PQ).energies[0]
    assert reader.energies[0].data.shape[1] == 21
    np.testing.assert_array_equal(reader.energies[0].data, full.data)
    assert reader.energies[0].units == full.units


def test_rewritten_file_is_read_again_in_full(tmp_path):
    rows = _numbered_rows(30)
    growing = tmp_path / "growing.en"
    growing.write_text("".join(rows[:10]))
    shutil.copy("tests/data/md-03.info", tmp_path / "growing.info")
    reader = Reader([str(growing)], MDEngineFormat.PQ)

    growing.write_text("".join(rows[1:13]))
    reader.read_changed({growing.resolve()})

    assert reader.energies[0].data.shape[1] == 12
    assert reader.energies[0].data[0, 0] == float(rows[1].split()[0])


@pytest.mark.parametrize("layout", ["middle", "end", "comment"])
def test_blank_and_comment_lines_do_not_duplicate_rows(tmp_path, layout):
    rows = _numbered_rows(20)
    extra = {"middle": "\n", "end": "", "comment": "# restart\n"}[layout]
    growing = tmp_path / "growing.en"
    text = "".join(rows[:5]) + extra + "".join(rows[5:10])
    growing.write_text(text + ("\n" if layout == "end" else ""))
    shutil.copy("tests/data/md-03.info", tmp_path / "growing.info")
    reader = Reader([str(growing)], MDEngineFormat.PQ)

    with open(growing, "a", encoding="utf-8") as handle:
        handle.write("".join(rows[10:12]))
    reader.read_changed({growing.resolve()})

    full = Reader([str(growing)], MDEngineFormat.PQ).energies[0]
    np.testing.assert_array_equal(reader.energies[0].data, full.data)
    assert reader.energies[0].data[0].tolist() == list(range(1, 13))
