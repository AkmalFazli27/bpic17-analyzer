from __future__ import annotations

import warnings

import pytest

pytest.importorskip("PySide6")

from bpic17.gui.workers import AnalysisWorker


def _run_worker(
    worker: AnalysisWorker,
) -> tuple[list[object], list[str], list[str], list[int]]:
    finished: list[object] = []
    errors: list[str] = []
    warnings_seen: list[str] = []
    progress: list[int] = []

    worker.signals.finished.connect(finished.append)
    worker.signals.error.connect(errors.append)
    worker.signals.warning.connect(warnings_seen.append)
    worker.signals.progress.connect(progress.append)
    worker.run()

    return finished, errors, warnings_seen, progress


def test_worker_emits_finished_result(qt_app):
    worker = AnalysisWorker(lambda: {"ok": True})

    finished, errors, warnings_seen, progress = _run_worker(worker)

    assert finished == [{"ok": True}]
    assert errors == []
    assert warnings_seen == []
    assert progress == []


def test_worker_injects_progress_callback(qt_app):
    def task(progress_cb):
        progress_cb(25)
        progress_cb(100)
        return "done"

    external: list[int] = []
    worker = AnalysisWorker(task, progress_cb=external.append)

    finished, errors, _, progress = _run_worker(worker)

    assert finished == ["done"]
    assert errors == []
    assert progress == [25, 100]
    assert external == [25, 100]


def test_worker_clamps_progress_to_percent_range(qt_app):
    def task(progress_cb):
        progress_cb(-5)
        progress_cb(150)
        return None

    _, _, _, progress = _run_worker(AnalysisWorker(task))

    assert progress == [0, 100]


def test_worker_captures_python_warnings(qt_app):
    def task():
        warnings.warn("data tidak lengkap", UserWarning)
        return 1

    finished, errors, warnings_seen, _ = _run_worker(AnalysisWorker(task))

    assert finished == [1]
    assert errors == []
    assert warnings_seen == ["UserWarning: data tidak lengkap"]


def test_worker_error_contains_traceback(qt_app):
    def task():
        raise ValueError("boom")

    finished, errors, _, _ = _run_worker(AnalysisWorker(task))

    assert finished == []
    assert len(errors) == 1
    assert "Traceback (most recent call last)" in errors[0]
    assert "ValueError: boom" in errors[0]


def test_worker_emits_warnings_before_error(qt_app):
    def task():
        warnings.warn("peringatan sebelum gagal", RuntimeWarning)
        raise RuntimeError("gagal")

    _, errors, warnings_seen, _ = _run_worker(AnalysisWorker(task))

    assert warnings_seen == ["RuntimeWarning: peringatan sebelum gagal"]
    assert len(errors) == 1
    assert "RuntimeError: gagal" in errors[0]
