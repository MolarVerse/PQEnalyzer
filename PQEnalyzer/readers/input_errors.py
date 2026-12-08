"""Tag read errors with the input file that caused them."""


def read_input(read_file, filename):
    """Read one input; on failure, record its name on the error."""
    try:
        return read_file(filename)
    except Exception as error:
        error.input_filename = str(filename)
        raise


def describe_read_error(error):
    """Return a one-line message that names the failing input file."""
    filename = getattr(error, "input_filename", None)
    if filename is None:
        return str(error)
    if error.__class__.__module__.startswith("PQAnalysis"):
        return f"Could not read {filename} (see the message above)."
    message = str(error)
    return message if filename in message else f"{filename}: {message}"
