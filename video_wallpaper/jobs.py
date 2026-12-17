"""Running slow work (ffmpeg, color analysis) off the UI thread."""

from collections.abc import Callable
from typing import Any

from PySide6.QtCore import QObject, QRunnable, QThreadPool, Signal


class _Signals(QObject):
    done = Signal(object)


class _Job(QRunnable):
    def __init__(self, fn: Callable[..., Any], args: tuple[Any, ...]):
        super().__init__()
        self.fn, self.args = fn, args
        self.signals = _Signals()

    def run(self):
        try:
            res = self.fn(*self.args)
        except Exception:  # noqa: BLE001 - keep the UI alive if one video is broken
            res = None
        try:
            self.signals.done.emit(res)
        except RuntimeError:  # window closed while this job was running
            pass


class JobRunner(QObject):
    """Runs `fn(*args)` on the thread pool and calls `on_done(result)` on the UI thread.

    The result is None if `fn` raised. Callers that may start a newer job before
    an older one finishes should check in `on_done` that the result is still wanted.
    """

    def __init__(self, parent: QObject | None = None):
        super().__init__(parent)
        self._pool = QThreadPool.globalInstance()
        self._running: set[_Job] = set()  # keep jobs alive until they report

    def run(self, fn: Callable[..., Any], *args, on_done: Callable[[Any], None]):
        job = _Job(fn, args)
        job.setAutoDelete(False)

        def finished(res, job=job):
            self._running.discard(job)
            on_done(res)

        job.signals.done.connect(finished)
        self._running.add(job)
        self._pool.start(job)
