"""Draw long lines with fewer points while keeping their peaks."""

import numpy as np

MAX_BUCKETS = 4000


def thin_lines(ax):
    """Thin every long line on ``ax`` to the visible x-range, now and on zoom."""
    lines = [line for line in ax.lines if _full_data(line) is not None]
    if not lines:
        return
    _rethin(ax)
    ax.callbacks.connect("xlim_changed", _rethin)


def _full_data(line):
    full = getattr(line, "_pqenalyzer_full", None)
    if full is not None:
        return full
    x, y = (np.asarray(data, dtype=float) for data in line.get_data())
    if x.size <= 2 * MAX_BUCKETS or x.shape != y.shape:
        return None
    line._pqenalyzer_full = (x, y)
    return line._pqenalyzer_full


def _rethin(ax):
    low, high = sorted(ax.get_xlim())
    for line in ax.lines:
        full = getattr(line, "_pqenalyzer_full", None)
        if full is not None:
            line.set_data(*thinned(*full, low, high))


def thinned(x, y, low=-np.inf, high=np.inf):
    """Return min/max points per bucket of the samples inside [low, high]."""
    inside = np.flatnonzero((x >= low) & (x <= high))
    if inside.size == 0:
        return x[:0], y[:0]
    first = max(int(inside[0]) - 1, 0)
    last = min(int(inside[-1]) + 1, x.size - 1)
    count = last - first + 1
    if count <= 2 * MAX_BUCKETS:
        return x[first:last + 1], y[first:last + 1]
    size = -(-count // MAX_BUCKETS)
    segment = np.full(MAX_BUCKETS * size, np.nan)
    segment[:count] = y[first:last + 1]
    rows = segment.reshape(MAX_BUCKETS, size)
    finite = np.isfinite(rows)
    low_index = np.argmin(np.where(finite, rows, np.inf), axis=1)
    high_index = np.argmax(np.where(finite, rows, -np.inf), axis=1)
    offsets = np.arange(MAX_BUCKETS) * size
    keep = np.unique(np.concatenate([offsets + low_index, offsets + high_index,
                                     [0, count - 1]]))
    keep = keep[keep < count] + first
    return x[keep], y[keep]
