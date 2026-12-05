from __future__ import annotations

import threading
import warnings

import pytest

pytest.importorskip("PySide6")

from bpic17.gui import dataset_io
from bpic17.gui.panels.dataset_panel import DatasetPanel
from bpic17.gui.state import AppState, DatasetStatus
from bpic17.gui.workers import WorkerRunner
from bpic17.models import AnalysisResult, LogInfo
from tests.gui_helpers import wait_until
from tests.helpers import make_log


def _sample_log():
    return make_log(
        [
            {"case": "C1", "activity": "A", "timestamp": "2020-01-01"},
            {"case": "C1", "activity": "B", "timestamp": "2020-01-02"},
            {"case": "C2", "activity": "A", "timestamp": "2020-01-01"},
        ]
    )


def _log_info(df) -> LogInfo:
    return LogInfo(
        file_name="sample.xes",
        status="valid",
        n_cases=int(df["case:concept:name"].nunique()),
        n_events=len(df),
        attributes=list(df.columns),
    )


def _result() -> AnalysisResult:
    return AnalysisResult(
        code="11.18",
        title="Test",
        rule="Rule",
        n_cases=1,
        denominator=1,
        percentage=100.0,
        mean_cycle_days=1.0,
        case_ids=["C1"],
    )


def test_dataset_panel_import_success(qt_app, monkeypatch):
    state = AppState()
    runner = WorkerRunner()
    panel = DatasetPanel(state, runner)
    panel.show()

    df = _sample_log()
    info = _log_info(df)
    state.set_results("11.18", _result())

    def fake_loader(path, progress_cb=None):
        if progress_cb is not None:
            progress_cb(40)
            progress_cb(100)
        return df, info

    monkeypatch.setattr(dataset_io, "load_dataset_file", fake_loader)

    panel.load_dataset("sample.xes")

    assert state.dataset_status is DatasetStatus.LOADING
    assert not panel.progress_bar.isHidden()

    assert wait_until(
        qt_app,
        runner,
        lambda: state.dataset_status is DatasetStatus.READY,
    )

    assert state.log_info is info
    assert state.df is df
    assert state.results_by_code == {}
    assert state.overview is None
    assert panel.file_value.text() == "sample.xes"
    assert panel.cases_value.text() == "2"
    assert panel.events_value.text() == "3"
    assert panel.progress_bar.value() == 100
    assert panel.progress_bar.isHidden()
    assert panel.import_button.isEnabled()
    assert panel.last_warnings == []
    panel.close()


def test_dataset_panel_shows_warnings(qt_app, monkeypatch):
    state = AppState()
    runner = WorkerRunner()
    panel = DatasetPanel(state, runner)
    panel.show()

    df = _sample_log()
    info = _log_info(df)

    def fake_loader(path, progress_cb=None):
        warnings.warn("kolom opsional hilang", UserWarning)
        return df, info

    monkeypatch.setattr(dataset_io, "load_dataset_file", fake_loader)

    panel.load_dataset("sample.xes")

    assert wait_until(
        qt_app,
        runner,
        lambda: state.dataset_status is DatasetStatus.READY,
    )
    assert panel.last_warnings == [
        "UserWarning: kolom opsional hilang"
    ]
    assert "kolom opsional hilang" in panel.message_view.toPlainText()
    assert not panel.message_view.isHidden()
    panel.close()


def test_dataset_panel_ignores_stale_import_result(qt_app, monkeypatch):
    state = AppState()
    runner = WorkerRunner()
    panel = DatasetPanel(state, runner)
    panel.show()

    first_df = _sample_log()
    first_info = _log_info(first_df)
    second_df = make_log(
        [
            {"case": "C1", "activity": "A", "timestamp": "2021-01-01"},
            {"case": "C2", "activity": "A", "timestamp": "2021-01-02"},
            {"case": "C3", "activity": "A", "timestamp": "2021-01-03"},
            {"case": "C4", "activity": "A", "timestamp": "2021-01-04"},
        ]
    )
    second_info = _log_info(second_df)
    second_info.file_name = "second.xes"

    started = threading.Event()
    release = threading.Event()

    def fake_loader(path, progress_cb=None):
        if str(path).endswith("first.xes"):
            started.set()
            release.wait(2)
            return first_df, first_info
        return second_df, second_info

    monkeypatch.setattr(dataset_io, "load_dataset_file", fake_loader)

    panel.load_dataset("first.xes")
    assert started.wait(2)

    state.set_dataset_status(DatasetStatus.READY, "paksa siap")
    panel.load_dataset("second.xes")

    assert wait_until(
        qt_app,
        runner,
        lambda: (
            state.dataset_status is DatasetStatus.READY
            and state.df is second_df
        ),
    )

    release.set()
    assert runner.wait_for_done(2000)
    qt_app.processEvents()

    assert state.df is second_df
    assert state.log_info is second_info
    assert panel.file_value.text() == "second.xes"
    panel.close()


def test_dataset_panel_error_preserves_previous_dataset(qt_app, monkeypatch):
    state = AppState()
    runner = WorkerRunner()
    panel = DatasetPanel(state, runner)
    panel.show()

    df = _sample_log()
    info = _log_info(df)
    state.set_dataset(df, info)
    previous = _result()
    state.set_results("11.18", previous)

    def failing_loader(path, progress_cb=None):
        raise ValueError("file rusak")

    monkeypatch.setattr(dataset_io, "load_dataset_file", failing_loader)

    panel.load_dataset("bad.xes")

    assert wait_until(
        qt_app,
        runner,
        lambda: state.dataset_status is DatasetStatus.READY,
    )

    assert state.df is df
    assert state.log_info is info
    assert state.overview is None
    assert state.results_for("11.18") == [previous]
    assert "file rusak" in panel.last_error
    assert "Traceback" in panel.last_error
    assert "file rusak" in panel.banner.message_label.text()
    assert "tetap sample.xes" in panel.banner.message_label.text()
    assert panel.banner.detail_edit.isHidden()
    assert panel.import_button.isEnabled()
    assert panel.progress_bar.isHidden()
    assert panel.file_value.text() == "sample.xes"
    panel.close()
