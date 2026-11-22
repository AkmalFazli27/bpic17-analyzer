from __future__ import annotations

from collections.abc import Callable

from PySide6.QtWidgets import QApplication

from bpic17.gui.workers import WorkerRunner


def wait_until(
    qt_app: QApplication,
    runner: WorkerRunner,
    predicate: Callable[[], bool],
    timeout_ms: int = 3000,
) -> bool:
    iterations = max(1, timeout_ms // 50)
    for _ in range(iterations):
        qt_app.processEvents()
        if predicate():
            return True
        runner.wait_for_done(50)
    qt_app.processEvents()
    return predicate()
