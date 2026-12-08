"""Stage changed inputs without disturbing the last good plot data."""

from pathlib import Path


def refreshed_energies(reader, paths, read_file, validate=None):
    """Return refreshed energies and the changed paths that failed to read."""
    energies = list(reader.energies)
    failed = {}
    changed = {Path(path).resolve() for path in paths}
    by_path = {}
    for index, filename in enumerate(reader.filenames):
        path = Path(filename).resolve()
        if path in changed:
            by_path.setdefault(path, []).append(index)
    for path, indices in by_path.items():
        try:
            energy = read_file(reader.filenames[indices[0]])
            candidate = list(energies)
            for index in indices:
                candidate[index] = energy
            if validate is not None:
                validate(candidate)
        except Exception as error:  # pylint: disable=broad-exception-caught
            failed[path] = error
            continue
        energies = candidate
    return energies, failed
