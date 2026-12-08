"""Click a plotted line to see which file it shows."""

import numpy as np

from .theme import palette_for_appearance_mode

PICK_RADIUS = 5
DIMMED_ALPHA = 0.18


class LinePicker:
    """Highlight the clicked line and name it; a click elsewhere clears it."""

    def __init__(self, figure, appearance_mode=None):
        self.figure = figure
        self.palette = palette_for_appearance_mode(appearance_mode)
        self.selected = None
        self.point = None
        self.annotation = None
        figure.canvas.mpl_connect("button_press_event", self.__press)

    def arm(self):
        """Make the current lines clickable and restore the highlight."""
        for ax in self.figure.axes:
            for line in ax.lines:
                if _name(line):
                    line.set_pickradius(PICK_RADIUS)
        self.__show()

    def clear(self):
        self.selected = None
        self.point = None
        self.__show()
        self.figure.canvas.draw_idle()

    def __press(self, event):
        if getattr(event, "dblclick", False) or getattr(event, "button", 1) != 1:
            return
        hit = _nearest_line(event)
        if hit is None:
            if self.selected is not None:
                self.clear()
            return
        line, index = hit
        self.selected = _name(line)
        self.point = (line.axes, index)
        self.__show()
        self.figure.canvas.draw_idle()

    def __show(self):
        if self.annotation is not None:
            if self.annotation.axes is not None:
                self.annotation.remove()
            self.annotation = None
        target = None
        names = {_name(line) for ax in self.figure.axes for line in ax.lines}
        selected = self.selected if self.selected in names else None
        for ax in self.figure.axes:
            for line in ax.lines:
                name = _name(line)
                if not name:
                    continue
                if not hasattr(line, "_picker_style"):
                    line._picker_style = (line.get_alpha(), line.get_linewidth())
                alpha, width = line._picker_style
                if selected is None:
                    line.set_alpha(alpha)
                    line.set_linewidth(width)
                elif name == selected:
                    line.set_alpha(1.0)
                    line.set_linewidth(width * 1.8)
                    line.set_zorder(max(line.get_zorder(), 5))
                    if self.point and ax is self.point[0]:
                        target = line
                else:
                    line.set_alpha(DIMMED_ALPHA)
                    line.set_linewidth(width)
        if target is None:
            return
        x, y = (np.asarray(data, dtype=float) for data in target.get_data())
        if x.size == 0:
            return
        index = min(self.point[1], x.size - 1)
        self.annotation = target.axes.annotate(
            f"{self.selected}\n{_number(y[index])} at {_number(x[index])}",
            xy=(x[index], y[index]),
            xytext=(10, 10), textcoords="offset points",
            fontsize="small",
            color=self.palette["text.color"],
            bbox={"boxstyle": "square,pad=0.35",
                  "facecolor": self.palette["annotation.facecolor"],
                  "edgecolor": self.palette["annotation.edgecolor"]},
            zorder=10,
        )
        self.annotation.set_in_layout(False)


def _name(line):
    gid = line.get_gid()
    if gid:
        return gid
    label = line.get_label()
    return "" if label.startswith("_") else label


def _number(value):
    return f"{value:.6g}" if np.isfinite(value) else "n/a"


def _nearest_line(event):
    """Return the clicked line closest to the pointer and its nearest point."""
    ax = getattr(event, "inaxes", None)
    if ax is None or event.x is None:
        return None
    best = None
    for line in ax.lines:
        if not _name(line) or not line.get_visible() or not line.contains(event)[0]:
            continue
        x, y = (np.asarray(data, dtype=float) for data in line.get_data())
        if x.size == 0:
            continue
        points = ax.transData.transform(np.column_stack([x, y]))
        distances = np.hypot(points[:, 0] - event.x, points[:, 1] - event.y)
        index = int(np.nanargmin(distances))
        if best is None or distances[index] < best[0]:
            best = (distances[index], line, index)
    return None if best is None else best[1:]
