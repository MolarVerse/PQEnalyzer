"""Read only the rows appended to a growing PQ energy file."""

from dataclasses import dataclass
import os
from pathlib import Path
import shutil
import tempfile

import numpy as np
from PQAnalysis.physical_data import Energy

TAIL_BYTES = 64


@dataclass
class _FileState:
    identity: tuple
    offset: int
    tail: bytes
    header: bytes
    info_filename: str | None
    info_stamp: tuple | None
    energy: object


class AppendedRows:
    """Remember where each parsed file ends so growth can be read alone."""

    def __init__(self):
        self.states = {}

    def remember(self, filename, energy, info_filename=None):
        """Record the byte offset after the rows parsed into ``energy``."""
        path = Path(filename).resolve()
        self.states.pop(path, None)
        with open(path, "rb") as handle:
            content = handle.read()
        header = _header(content)
        offset = _end_of_rows(content, len(header), int(energy.data.shape[1]))
        if offset is None:
            return
        stat = os.stat(path)
        self.states[path] = _FileState(
            (stat.st_dev, stat.st_ino), offset,
            content[max(0, offset - TAIL_BYTES):offset], header,
            info_filename, _stamp(info_filename), energy)

    def read(self, filename, current, read_file):
        """Return ``current`` plus appended rows, or ``None`` to read it all."""
        path = Path(filename).resolve()
        state = self.states.get(path)
        try:
            stat = os.stat(path)
        except OSError:
            return None
        if (state is None or state.energy is not current
                or (stat.st_dev, stat.st_ino) != state.identity
                or stat.st_size < state.offset
                or _stamp(state.info_filename) != state.info_stamp):
            return None
        with open(path, "rb") as handle:
            handle.seek(state.offset - len(state.tail))
            if handle.read(len(state.tail)) != state.tail:
                return None
            appended = handle.read()
        cut = appended.rfind(b"\n")
        if cut < 0:
            return current
        block = appended[:cut + 1]
        if not block.strip():
            state.offset += cut + 1
            return current

        with tempfile.TemporaryDirectory() as directory:
            sample = Path(directory) / path.name
            sample.write_bytes(state.header + block)
            if state.info_filename is not None:
                shutil.copy(state.info_filename, sample.with_suffix(".info"))
            rows = read_file(str(sample))
        if rows.info != current.info or rows.units != current.units:
            return None

        energy = Energy(np.concatenate([current.data, rows.data], axis=1),
                        current.info, current.units)
        state.offset += cut + 1
        state.tail = (state.tail + block)[-TAIL_BYTES:]
        state.energy = energy
        return energy


def _header(content):
    """Return the leading comment and blank lines of a file."""
    end = 0
    for line in content.splitlines(keepends=True):
        stripped = line.strip()
        if stripped and not stripped.startswith(b"#"):
            break
        if not line.endswith(b"\n"):
            break
        end += len(line)
    return content[:end]


def _stamp(filename):
    """Return the size and change time of an optional sidecar file."""
    if filename is None:
        return None
    try:
        stat = os.stat(filename)
    except OSError:
        return None
    return stat.st_size, stat.st_mtime_ns


def _end_of_rows(content, start, rows):
    """Return the byte offset after the ``rows``-th data line, or ``None``."""
    if rows == 0:
        return start
    position = start
    found = 0
    while found < rows:
        end = content.find(b"\n", position)
        if end < 0:
            return None
        line = content[position:end].strip()
        if line and not line.startswith(b"#"):
            found += 1
        position = end + 1
    return position
