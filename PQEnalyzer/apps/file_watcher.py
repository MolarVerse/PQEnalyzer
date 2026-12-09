"""
File-change watcher used by the GUI auto-refresh flow.
"""

import contextlib
import logging
from pathlib import Path
from threading import Lock

from .._logging import get_logger

try:
    from watchdog.events import FileSystemEventHandler
    from watchdog.observers import Observer
    from watchdog.observers.polling import PollingObserver
except ImportError:  # pragma: no cover - dependency is installed at runtime
    FileSystemEventHandler = object
    Observer = None
    PollingObserver = None


logger = get_logger(__name__)


def use_plain_watchdog_loggers():
    """
    Undo PQAnalysis' raising logger class for watchdog's loggers.

    PQAnalysis sets a logger class whose ``error`` raises; a watchdog error
    log would then kill the observer thread and stop Auto-Refresh.
    """

    for name, existing in list(logging.Logger.manager.loggerDict.items()):
        if (name.startswith("watchdog") and isinstance(existing, logging.Logger)
                and type(existing) is not logging.Logger):
            existing.__class__ = logging.Logger


use_plain_watchdog_loggers()


class _InputFileEventHandler(FileSystemEventHandler):
    """
    Forward watchdog events for files currently loaded in the app.
    """

    def __init__(self, watcher):
        self.watcher = watcher

    def on_any_event(self, event):
        """
        Handle writes, atomically replaced files, and close-write events.
        """

        if event.event_type not in {"modified", "created", "moved", "closed"}:
            return

        self.watcher.notify(event)


class FileChangeWatcher:
    """
    Watch loaded input files and collect changes for the GUI.
    """

    def __init__(self, filenames):
        self.filenames = {Path(filename).resolve() for filename in filenames}
        self._changed = set()
        self._lock = Lock()
        self.observer = None
        self.mode = None

    def start(self) -> bool:
        """
        Start watching parent folders of the configured files.
        """

        if Observer is None:
            logger.warning("Auto-refresh unavailable: watchdog is not installed.")
            return False

        use_plain_watchdog_loggers()
        handler = _InputFileEventHandler(self)
        directories = sorted({
            filename.parent for filename in self.filenames
        })
        try:
            self.__start_observer(Observer, handler, directories)
        except OSError as error:
            self.__stop_observer()
            logger.warning(
                "Native auto-refresh unavailable (%s); using polling.",
                error,
            )
        else:
            self.mode = "native"
            return True

        if PollingObserver is None:
            return False

        try:
            self.__start_observer(PollingObserver, handler, directories)
        except OSError as error:
            self.__stop_observer()
            logger.warning("Auto-refresh unavailable: %s", error)
            return False

        self.mode = "polling"
        return True

    def stop(self) -> None:
        """
        Stop the background observer if it is running.
        """

        self.__stop_observer()

    def notify(self, event) -> None:
        """Collect changed inputs without calling Tk from the observer thread."""
        if getattr(event, "is_directory", False):
            return
        paths = {Path(path).resolve() for path in (
            getattr(event, "src_path", None), getattr(event, "dest_path", None),
        ) if path}
        with self._lock:
            self._changed.update(self.filenames.intersection(paths))

    def take_changes(self):
        """Return each changed input once per GUI update."""
        with self._lock:
            changes, self._changed = self._changed, set()
        return changes

    def __start_observer(self, observer_type, handler, directories):
        """
        Start one watchdog observer implementation.
        """

        self.observer = observer_type()
        for directory in directories:
            self.observer.schedule(handler, str(directory), recursive=False)
        self.observer.start()

    def __stop_observer(self):
        """
        Stop a complete or partially started observer.
        """

        observer = self.observer
        self.observer = None
        self.mode = None
        if observer is None:
            return

        observer.stop()
        with contextlib.suppress(RuntimeError):
            observer.join(timeout=1.0)
