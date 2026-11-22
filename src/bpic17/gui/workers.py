from __future__ import annotations

import inspect
import traceback
import warnings
from collections.abc import Callable
from typing import Any

from PySide6.QtCore import QObject, QRunnable, QThreadPool, Signal

ProgressCallback = Callable[[int], None]


def _supports_progress_cb(fn: Callable[..., Any]) -> bool:
    try:
        return "progress_cb" in inspect.signature(fn).parameters
    except (TypeError, ValueError):
        return False


class WorkerSignals(QObject):
    progress = Signal(int)
    warning = Signal(str)
    finished = Signal(object)
    error = Signal(str)


class AnalysisWorker(QRunnable):
    """Run a backend callable outside the GUI thread."""

    def __init__(
        self,
        fn: Callable[..., Any],
        *args: Any,
        progress_cb: ProgressCallback | None = None,
        **kwargs: Any,
    ) -> None:
        super().__init__()
        self.fn = fn
        self.args = args
        self.kwargs = kwargs
        self.signals = WorkerSignals()
        self._progress_cb = progress_cb
        self._supports_progress = _supports_progress_cb(fn)

    def _progress(self, value: int) -> None:
        progress = max(0, min(100, int(value)))
        self.signals.progress.emit(progress)
        if self._progress_cb is not None:
            self._progress_cb(progress)

    def _emit_warnings(self, caught: list[warnings.WarningMessage]) -> None:
        for item in caught:
            self.signals.warning.emit(
                f"{item.category.__name__}: {item.message}"
            )

    def run(self) -> None:
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            try:
                kwargs = dict(self.kwargs)
                if self._supports_progress:
                    kwargs.setdefault("progress_cb", self._progress)
                result = self.fn(*self.args, **kwargs)
            except Exception:
                self._emit_warnings(caught)
                self.signals.error.emit(traceback.format_exc())
            else:
                self._emit_warnings(caught)
                self.signals.finished.emit(result)


class WorkerRunner(QObject):
    """Own a thread pool and keep active workers alive."""

    def __init__(
        self,
        parent: QObject | None = None,
        max_threads: int = 2,
    ) -> None:
        super().__init__(parent)
        self._pool = QThreadPool(self)
        self._pool.setMaxThreadCount(max_threads)
        self._workers: set[AnalysisWorker] = set()

    @property
    def pool(self) -> QThreadPool:
        return self._pool

    @property
    def active_worker_count(self) -> int:
        return len(self._workers)

    def start(
        self,
        worker: AnalysisWorker,
        *,
        on_finished: Callable[[object], None],
        on_error: Callable[[str], None],
        on_progress: Callable[[int], None] | None = None,
        on_warning: Callable[[str], None] | None = None,
    ) -> None:
        self._workers.add(worker)
        worker.signals.finished.connect(
            lambda _result, current=worker: self._release(current)
        )
        worker.signals.error.connect(
            lambda _message, current=worker: self._release(current)
        )
        worker.signals.finished.connect(on_finished)
        worker.signals.error.connect(on_error)
        if on_progress is not None:
            worker.signals.progress.connect(on_progress)
        if on_warning is not None:
            worker.signals.warning.connect(on_warning)
        self._pool.start(worker)

    def _release(self, worker: AnalysisWorker) -> None:
        self._workers.discard(worker)

    def wait_for_done(self, msecs: int = -1) -> bool:
        return self._pool.waitForDone(msecs)
