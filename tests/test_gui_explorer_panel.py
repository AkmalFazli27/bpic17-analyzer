from __future__ import annotations

import pandas as pd
import pytest

pytest.importorskip("PySide6")

from bpic17.gui.main_window import MainWindow
from bpic17.gui.panels.explorer_panel import ExplorerPanel
from bpic17.gui.state import AppState
from bpic17.gui.workers import WorkerRunner
from bpic17.models import AnalysisResult, LogInfo
from tests.helpers import make_log


def _log_info(df: pd.DataFrame, file_name: str = "test.xes") -> LogInfo:
    return LogInfo(
        file_name=file_name,
        status="valid",
        n_cases=int(df["case:concept:name"].nunique()) if not df.empty else 0,
        n_events=len(df),
        attributes=list(df.columns),
    )


def _sample_log() -> pd.DataFrame:
    return make_log(
        [
            {
                "case": "C1",
                "activity": "W_Assess Potential Fraud",
                "timestamp": "2020-01-01 09:00:00",
                "lifecycle": "complete",
                "resource": "R1",
            },
            {
                "case": "C1",
                "activity": "O_Accepted",
                "timestamp": "2020-01-01 10:00:00",
                "lifecycle": "complete",
                "resource": "R1",
            },
            {
                "case": "C2",
                "activity": "O_Cancelled",
                "timestamp": "2020-01-02 09:00:00",
                "lifecycle": "complete",
                "resource": "R2",
            },
        ]
    )


def test_explorer_panel_initial_empty_dataset(qt_app):
    state = AppState()
    runner = WorkerRunner()
    panel = ExplorerPanel(state, runner)

    assert panel.selected_case_id is None
    assert "Belum ada dataset" in panel.status_label.text()
    assert panel.case_table.table_model.rowCount() == 0
    assert panel.timeline_view.table_model.rowCount() == 0
    assert "Pilih case" in panel.case_summary_label.text()


def test_explorer_panel_dataset_loaded_and_selection(qt_app):
    state = AppState()
    runner = WorkerRunner()
    panel = ExplorerPanel(state, runner)

    df = _sample_log()
    state.set_dataset(df, _log_info(df))

    assert "2 case tersedia" in panel.status_label.text()
    assert panel.case_table.table_model.rowCount() == 2

    # Select C1
    assert panel.select_case("C1")
    assert panel.selected_case_id == "C1"
    assert panel.timeline_view.current_case_id == "C1"
    assert panel.timeline_view.table_model.rowCount() == 2

    # Select C2
    assert panel.select_case("C2")
    assert panel.selected_case_id == "C2"
    assert panel.timeline_view.table_model.rowCount() == 1


def test_explorer_panel_case_summary_metrics(qt_app):
    state = AppState()
    runner = WorkerRunner()
    panel = ExplorerPanel(state, runner)

    df = _sample_log()
    state.set_dataset(df, _log_info(df))
    panel.select_case("C1")

    assert "C1" in panel.case_summary_label.text()
    assert panel.case_events_value.text() == "2"
    assert panel.case_duration_value.text() == "1.00 jam"
    assert panel.case_start_value.text() == "W_Assess Potential Fraud"
    assert panel.case_end_value.text() == "O_Accepted"
    assert panel.case_resources_value.text() == "1"

    panel.select_case("C2")
    assert "C2" in panel.case_summary_label.text()
    assert panel.case_events_value.text() == "1"
    assert panel.case_duration_value.text() == "0 detik"
    assert panel.case_start_value.text() == "O_Cancelled"
    assert panel.case_end_value.text() == "O_Cancelled"
    assert panel.case_resources_value.text() == "1"


def test_explorer_panel_dataset_cleared(qt_app):
    state = AppState()
    runner = WorkerRunner()
    panel = ExplorerPanel(state, runner)

    df = _sample_log()
    state.set_dataset(df, _log_info(df))
    panel.select_case("C1")
    assert panel.selected_case_id == "C1"

    state.clear_dataset()
    assert panel.selected_case_id is None
    assert panel.case_table.table_model.rowCount() == 0
    assert panel.timeline_view.table_model.rowCount() == 0
    assert "Belum ada dataset" in panel.status_label.text()


def test_explorer_panel_main_window_integration(qt_app):
    window = MainWindow()
    assert hasattr(window, "explorer_panel")
    assert window.explorer_panel.state is window.state
    assert window.explorer_panel.runner is window.worker_runner

    df = _sample_log()
    window.state.set_dataset(df, _log_info(df))

    assert window.explorer_panel.case_table.table_model.rowCount() == 2
    window.close()
