"""
Reader orchestration for PQAnalysis energy files.

PQEnalyzer deliberately delegates file parsing to PQAnalysis. The Reader class
adds the application-specific guarantees needed before a GUI or terminal plot
can compare multiple files.
"""

from pathlib import Path
import shutil
import tempfile

import numpy as np
from PQAnalysis.io import EnergyFileReader, InfoFileReader
from PQAnalysis.physical_data import Energy
from PQAnalysis.traj import MDEngineFormat

from .appended_rows import AppendedRows
from .changed_files import refreshed_energies
from .input_errors import read_input
from .energy_header import EnergyHeaderError, has_pq_header, read_pq_header


class Reader:
    """
    Read energy files with PQAnalysis and validate plot compatibility.

    PQAnalysis owns the energy-file parsing. This wrapper keeps the
    PQEnalyzer-specific behavior around multi-file reads: every selected file
    must use compatible units for parameters that appear in more than one file.

    Attributes
    ----------
    energies : list
        A list of parsed PQAnalysis Energy objects.
    filenames : list
        The energy filenames to read.
    md_format : MDEngineFormat
        The molecular dynamics engine format.

    Methods
    -------
    read()
        Read all configured energy files.
    read_last()
        Refresh only the last configured energy file.


    Examples
    --------
    >>> reader = Reader(["md-01.en", "md-02.en"], MDEngineFormat.PQ)
    >>> reader.read()
    >>> reader.energies[0].temperature_unit
    'K'
    """

    def __init__(self, filenames, md_format):
        """
        Read the configured files immediately.

        Parameters
        ----------
        filenames : list
            A list of filenames.
        md_format : MDEngineFormat
            The molecular dynamics engine format.

        Raises
        ------
        ValueError
            If no filenames are provided or if multiple files are not
            compatible for plotting.
        """

        self.energies = []
        self.filenames = list(filenames)
        self.md_format = md_format
        self.__appended_rows = AppendedRows()
        self.read()

    def read(self):
        """
        Read all energy files through PQAnalysis and validate compatibility.

        Existing ``energies`` are replaced only after all files have been read
        and validated.
        """

        self.__validate_filenames()

        energies = [
            read_input(self.__load_energy_file, filename)
            for filename in self.filenames
        ]

        self.__validate_energy_compatibility(energies)

        self.energies = energies

    def read_changed(self, paths):
        """Replace readable changed inputs; return the ones that failed."""
        current = dict(zip(self.filenames, self.energies))
        self.energies, failed = refreshed_energies(
            self, paths,
            lambda filename: self.__refresh_energy_file(
                filename, current.get(filename)),
            self.__validate_energy_compatibility)
        return failed

    def read_last(self):
        """
        Refresh the last energy file while preserving compatibility checks.

        This is used by live/follow plotting so the newest file can grow on
        disk without rebuilding the whole Reader object.
        """

        self.__validate_filenames()

        refreshed_energy = self.__refresh_energy_file(
            self.filenames[-1], self.energies[-1] if self.energies else None)
        refreshed_energies = [*self.energies]
        refreshed_energies[-1] = refreshed_energy

        self.__validate_energy_compatibility(refreshed_energies)
        self.energies[-1] = refreshed_energy

    def __load_energy_file(self, filename):
        """
        Read a whole energy file and remember where its rows end.
        """

        energy = self.__read_energy_file(filename)
        if self.md_format == MDEngineFormat.PQ:
            info_filename = None
            if not has_pq_header(filename):
                info_filename = EnergyFileReader(
                    filename, engine_format=self.md_format).info_filename
            self.__appended_rows.remember(filename, energy, info_filename)
        return energy

    def __refresh_energy_file(self, filename, current):
        """
        Read only appended rows when possible, otherwise the whole file.
        """

        if current is not None and self.md_format == MDEngineFormat.PQ:
            energy = self.__appended_rows.read(
                filename, current, self.__read_energy_file)
            if energy is not None:
                return energy
        return self.__load_energy_file(filename)

    def __read_energy_file(self, filename):
        """
        Read one energy file with PQAnalysis using this Reader's MD format.

        A PQ header describes the data directly; sidecars label legacy files.
        """

        if not _has_data_rows(filename):
            return self.__empty_energy(filename)

        if self.md_format != MDEngineFormat.PQ or not has_pq_header(filename):
            return EnergyFileReader(filename, engine_format=self.md_format).read()

        info, units = read_pq_header(filename)
        with open(filename, encoding="utf-8") as handle:
            first_row = next((line for line in handle
                              if line.strip() and not line.lstrip().startswith("#")), "")
        data_columns = len(first_row.split())
        if len(info) != data_columns:
            raise EnergyHeaderError(
                f"{filename}: the header lists {len(info)} columns, "
                f"but the data has {data_columns}.")

        energy = EnergyFileReader(filename, engine_format=self.md_format,
                                  use_info_file=False).read()
        if energy.info_given:
            return energy
        return Energy(energy.data, info, units)

    def __empty_energy(self, filename):
        """
        Return a zero-row energy with the columns PQAnalysis would read.
        """

        if self.md_format == MDEngineFormat.PQ and has_pq_header(filename):
            info_filename = None
            columns = len(read_pq_header(filename)[0])
        else:
            info_filename = EnergyFileReader(
                filename, engine_format=self.md_format).info_filename
            columns = len(InfoFileReader(
                info_filename, engine_format=self.md_format).read()[0])
        if not columns:
            return EnergyFileReader(
                filename, engine_format=self.md_format).read()

        with open(filename, encoding="utf-8") as handle:
            comments = [line for line in handle if line.lstrip().startswith("#")]
        with tempfile.TemporaryDirectory() as directory:
            sample = Path(directory) / Path(filename).name
            sample.write_text("".join(comments) + " ".join(["0"] * columns) + "\n",
                              encoding="utf-8")
            if info_filename is not None:
                shutil.copy(info_filename, sample.with_suffix(".info"))
            energy = self.__read_energy_file(str(sample))
        return Energy(np.zeros((energy.data.shape[0], 0)), energy.info,
                      energy.units)

    def __validate_filenames(self):
        """
        Reject empty input before handing control to PQAnalysis.
        """

        if len(self.filenames) == 0:
            raise ValueError(
                "The list of filenames is empty. Provide a list of filenames.")

    def __validate_energy_compatibility(self, energies):
        """
        Check if shared energy parameters use matching units.

        Multi-file plots can omit files that do not expose a selected
        parameter. If two files expose the same parameter label, that label
        must still use the same unit in both files.
        """

        units_by_parameter = {}
        reference_filename_by_parameter = {}

        for filename, energy in zip(self.filenames, energies):
            for parameter, unit in energy.units.items():
                if parameter not in units_by_parameter:
                    units_by_parameter[parameter] = unit
                    reference_filename_by_parameter[parameter] = filename
                    continue

                if unit != units_by_parameter[parameter]:
                    reference_filename = reference_filename_by_parameter[
                        parameter]
                    raise ValueError(
                        "The energy files do not have the same units for "
                        f"{parameter}: {reference_filename} and {filename}.")


def _has_data_rows(filename):
    """
    Return whether an energy file has at least one non-comment row.
    """

    try:
        with open(filename, encoding="utf-8") as handle:
            return any(line.strip() and not line.lstrip().startswith("#")
                       for line in handle)
    except OSError:
        return True
