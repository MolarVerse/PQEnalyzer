"""Keep the user's zoom and pan when a plot redraws for new data."""

import numpy as np


class ViewKeeper:
    """Remember zoomed panels; Home returns them to following the data."""

    def __init__(self, figure):
        self.figure = figure
        self.saved = {}
        self.home = {}
        self._busy = False

    def start(self):
        """Ignore limit changes made by the redraw itself."""
        self._busy = True

    def finish(self, axes_by_key):
        """Restore zoomed views and watch the new axes for user changes."""
        self._busy = True
        for key, ax in axes_by_key.items():
            view = self.saved.get(key)
            if view is not None:
                ax.set_xlim(view[0])
                ax.set_ylim(view[1])
        if not self.saved:
            self.home = {key: _view(ax) for key, ax in axes_by_key.items()}
            toolbar = getattr(self.figure.canvas, "toolbar", None)
            if hasattr(toolbar, "update"):
                toolbar.update()
        for key, ax in axes_by_key.items():
            for signal in ("xlim_changed", "ylim_changed"):
                ax.callbacks.connect(
                    signal, lambda changed, key=key: self.__changed(key, changed))
        self._busy = False

    def __changed(self, key, ax):
        if self._busy:
            return
        view = _view(ax)
        home = self.home.get(key)
        if home is not None and np.allclose(view, home):
            self.saved.pop(key, None)
        else:
            self.saved[key] = view


def _view(ax):
    return tuple(ax.get_xlim()), tuple(ax.get_ylim())
