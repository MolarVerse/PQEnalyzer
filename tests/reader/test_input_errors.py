import shutil

import pytest
from PQAnalysis.physical_data import EnergyError
from PQAnalysis.traj import MDEngineFormat

from PQEnalyzer.readers import Reader
from PQEnalyzer.readers.input_errors import describe_read_error


def test_unreadable_file_is_named(tmp_path):
    good = tmp_path / "run-1.en"
    odd = tmp_path / "odd.en"
    data = open("tests/data/md-01.en", encoding="utf-8").read().splitlines()
    good.write_text("\n".join(data) + "\n")
    odd.write_text("\n".join(" ".join(row.split()[:4]) for row in data) + "\n")
    for path in (good, odd):
        shutil.copy("tests/data/md-01.info", path.with_suffix(".info"))

    with pytest.raises(EnergyError) as error:
        Reader([str(good), str(odd)], MDEngineFormat.PQ)

    assert error.value.input_filename == str(odd)
    assert describe_read_error(error.value) == (
        f"Could not read {odd} (see the message above).")


def test_describe_read_error_prefixes_missing_name():
    error = ValueError("bad row")
    error.input_filename = "run-7.en"

    assert describe_read_error(error) == "run-7.en: bad row"
    assert describe_read_error(ValueError("plain")) == "plain"

    error = ValueError("run-7.en has 3 columns")
    error.input_filename = "run-7.en"
    assert describe_read_error(error) == "run-7.en has 3 columns"
