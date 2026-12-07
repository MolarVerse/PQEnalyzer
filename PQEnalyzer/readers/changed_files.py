"""Stage changed inputs without disturbing the last good plot data."""

from pathlib import Path


def refreshed_energies(reader, paths, read_file):
    replacements = {}
    energies = list(reader.energies)
    for index, filename in enumerate(reader.filenames):
        path = Path(filename).resolve()
        if path in paths:
            if path not in replacements:
                replacements[path] = read_file(filename)
            energies[index] = replacements[path]
    return energies
