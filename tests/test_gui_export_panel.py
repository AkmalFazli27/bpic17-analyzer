from __future__ import annotations

import pandas as pd
import pytest

pytest.importorskip("PySide6")

from bpic17.gui.main_window import MainWindow
from bpic17.gui.panels.export_panel import ExportPanel
from bpic17.gui.state import AppState
from bpic17.gui.workers import WorkerRunner
from bpic17.models import LogInfo
from tests.helpers import make_log


def _log_info(df: pd.DataFrame, file_name: str = "sample.xes") -> LogInfo:
    return LogInfo(
        file_name=file_name,
        status="valid",
        n_cases=int(df["case:concept:name"].nunique()),
        n_events=len(df),
        attributes=list(df.columns),
    )


def _sample_log() -> pd.DataFrame:
    return make_log(
        [
            {"case": "C1", "activity": "Start", "timestamp": "2020-01-01 08:00:00"},
            {"case": "C1", "activity": "Review", "timestamp": "2020-01-01 10:00:00"},
            {"case": "C2", "activity": "Start", "timestamp": "2020-01-02 09:00:00"},
            {"case": "C2", "activity": "End", "timestamp": "2020-01-03 09:00:00"},
        ]
    )


def test_export_panel_initial_disabled_state(qt_app):
    state = AppState()
    runner = WorkerRunner()
    panel = ExportPanel(state, runner)

    assert not panel.export_log_button.isEnabled()
    assert not panel.export_xes_button.isEnabled()
    assert not panel.export_overview_button.isEnabled()
    assert not panel.export_variants_button.isEnabled()
    assert not panel.overview_combo.isEnabled()
    assert "Belum ada dataset" in panel.status_label.text()


def test_export_panel_enables_when_dataset_loaded(qt_app):
    state = AppState()
    runner = WorkerRunner()
    panel = ExportPanel(state, runner)

    df = _sample_log()
    state.set_dataset(df, _log_info(df))

    assert panel.export_log_button.isEnabled()
    assert panel.export_xes_button.isEnabled()
    assert panel.export_overview_button.isEnabled()
    assert panel.export_variants_button.isEnabled()
    assert panel.overview_combo.isEnabled()
    assert "4 event" in panel.status_label.text()


def test_export_panel_writes_csv_outputs(qt_app, tmp_path):
    state = AppState()
    runner = WorkerRunner()
    panel = ExportPanel(state, runner)

    df = _sample_log()
    state.set_dataset(df, _log_info(df))

    log_path = tmp_path / "active_log.csv"
    assert panel.export_log_to_path(log_path)
    assert log_path.is_file()
    assert len(pd.read_csv(log_path)) == 4

    act_path = tmp_path / "activities.csv"
    assert panel.export_overview_to_path("activities", act_path)
    act_df = pd.read_csv(act_path)
    assert set(act_df.columns) == {"activity", "count"}

    dur_path = tmp_path / "durations.csv"
    assert panel.export_overview_to_path("durations", dur_path)
    dur_df = pd.read_csv(dur_path)
    assert set(dur_df.columns) == {"case_id", "duration_days"}
    assert len(dur_df) == 2

    var_path = tmp_path / "variants.csv"
    assert panel.export_variants_to_path(var_path)
    var_df = pd.read_csv(var_path)
    assert len(var_df) == 2
    assert "trace_pattern" in var_df.columns

    xes_path = tmp_path / "sublog.xes"
    assert panel.export_xes_to_path(xes_path)
    assert xes_path.is_file()
    assert "Sukses" in panel.feedback_label.text()

    assert not panel.export_xes_to_path(tmp_path)
    assert "Gagal" in panel.feedback_label.text()


def test_export_panel_handles_error_gracefully(qt_app, tmp_path):
    state = AppState()
    runner = WorkerRunner()
    panel = ExportPanel(state, runner)

    df = _sample_log()
    state.set_dataset(df, _log_info(df))

    # Passing an existing directory as CSV target should fail gracefully
    ok = panel.export_log_to_path(tmp_path)
    assert not ok
    assert panel.last_error != ""
    assert "Gagal" in panel.feedback_label.text()


def test_export_panel_main_window_integration(qt_app):
    window = MainWindow()
    assert hasattr(window, "export_panel")
    assert window.export_panel.state is window.state
    assert window.export_panel.runner is window.worker_runner

    df = _sample_log()
    window.state.set_dataset(df, _log_info(df))

    assert window.export_panel.export_log_button.isEnabled()
    window.close()
