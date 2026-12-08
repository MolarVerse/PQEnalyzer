import pytest
from PQAnalysis.traj import MDEngineFormat

from PQEnalyzer.energy_access import (
    available_parameters,
    parameter_unit,
    parameter_values,
)
from PQEnalyzer.readers import Reader
from PQEnalyzer.readers.energy_header import (
    EnergyHeaderError,
    has_pq_header,
    read_pq_header,
)
from PQEnalyzer.readers.factory import create_reader


PQ_HEADER = (
    "# PQ energy file 1\n"
    "#SIMULATION-TIME[step] TEMPERATURE[K] E(TOT)[kcal/mol]\n"
)
DATA = (
    "1 300.0 -10.5\n"
    "2 301.0 -10.7\n"
)


def write_energy(tmp_path, text, name="md.en"):
    energy_file = tmp_path / name
    energy_file.write_text(text)
    return str(energy_file)


def test_has_pq_header(tmp_path):
    assert has_pq_header(write_energy(tmp_path, PQ_HEADER + DATA))
    assert not has_pq_header(write_energy(tmp_path, DATA, "plain.en"))
    assert not has_pq_header(write_energy(tmp_path, "", "empty.en"))
    assert not has_pq_header(str(tmp_path / "missing.en"))


def test_read_pq_header_returns_names_and_units(tmp_path):
    info, units = read_pq_header(write_energy(tmp_path, PQ_HEADER + DATA))

    assert info == {
        "SIMULATION-TIME": 0,
        "TEMPERATURE": 1,
        "E(TOT)": 2,
    }
    assert units["SIMULATION-TIME"] == "step"
    assert units["E(TOT)"] == "kcal/mol"


def test_read_pq_header_skips_metadata_lines(tmp_path):
    text = PQ_HEADER.replace("\n#SIM", "\n# timestep = 0.5 fs\n#SIM") + DATA
    info, _ = read_pq_header(write_energy(tmp_path, text))

    assert list(info) == ["SIMULATION-TIME", "TEMPERATURE", "E(TOT)"]


@pytest.mark.parametrize(
    ("text", "message"),
    [
        (DATA, "does not start"),
        ("# PQ energy file 1\n", "does not start"),
        ("# PQ energy file 1\n1 0.002\n", "does not start"),
        ("# PQ energy file 1\n# timestep = 0.5 fs\n", "invalid header"),
        ("# PQ energy file 1\n#STEP[-] TIME\n", "invalid header column"),
        ("# PQ energy file 1\n#STEP[-] STEP[-]\n", "duplicate"),
        ("# PQ energy file 1\n#\n", "no columns"),
    ],
)
def test_read_pq_header_rejects_malformed_headers(tmp_path, text, message):
    with pytest.raises(EnergyHeaderError, match=message):
        read_pq_header(write_energy(tmp_path, text))


def test_reader_takes_names_from_header_without_info_file(tmp_path):
    energy_file = write_energy(tmp_path, PQ_HEADER + DATA)

    energy = Reader([energy_file], MDEngineFormat.PQ).energies[0]

    assert available_parameters([energy]) == [
        "SIMULATION-TIME",
        "TEMPERATURE",
        "E(TOT)",
    ]
    assert parameter_values(energy, "TEMPERATURE").tolist() == [300.0, 301.0]
    assert parameter_values(energy, "SIMULATION-TIME").tolist() == [1, 2]
    assert parameter_unit(energy, "E(TOT)") == "kcal/mol"


def test_reader_prefers_header_over_conflicting_info_file(tmp_path):
    energy_file = write_energy(tmp_path, PQ_HEADER + DATA)
    (tmp_path / "md.info").write_text(
        "-----\n"
        "| PQ info file |\n"
        "-----\n"
        "|   A   1 x   B   2 y |\n"
        "|   C   1 z |\n"
        "-----\n")

    energy = Reader([energy_file], MDEngineFormat.PQ).energies[0]

    assert list(energy.info) == ["SIMULATION-TIME", "TEMPERATURE", "E(TOT)"]
    assert parameter_unit(energy, "TEMPERATURE") == "K"
    assert parameter_values(energy, "TEMPERATURE").tolist() == [300.0, 301.0]


def test_reader_rejects_header_column_count_mismatch(tmp_path):
    energy_file = write_energy(tmp_path, PQ_HEADER + "1 300.0\n")

    with pytest.raises(EnergyHeaderError, match="lists 3 columns.*has 2"):
        Reader([energy_file], MDEngineFormat.PQ)


def test_reader_opens_header_without_data_as_empty(tmp_path):
    energy_file = write_energy(tmp_path, PQ_HEADER)

    energy = Reader([energy_file], MDEngineFormat.PQ).energies[0]

    assert list(energy.info) == ["SIMULATION-TIME", "TEMPERATURE", "E(TOT)"]
    assert parameter_unit(energy, "TEMPERATURE") == "K"
    assert parameter_values(energy, "TEMPERATURE").size == 0


def test_create_reader_detects_header_only_pq_file(tmp_path):
    energy_file = write_energy(tmp_path, PQ_HEADER + DATA)

    reader = create_reader([energy_file])

    assert reader.md_format == MDEngineFormat.PQ
    assert "E(TOT)" in reader.energies[0].info
