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
    assert "Pilih case" in panel.membership_summary.text()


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


def test_explorer_panel_membership_display_without_and_with_analysis(qt_app):
    state = AppState()
    runner = WorkerRunner()
    panel = ExplorerPanel(state, runner)

    df = _sample_log()
    state.set_dataset(df, _log_info(df))
    panel.select_case("C1")

    # Before analysis is run
    assert "Belum ada analisis" in panel.membership_summary.text()
    assert panel.member_11_7.text() == "Belum dijalankan"
    assert panel.member_11_15.text() == "Belum dijalankan"
    assert panel.member_11_18.text() == "Belum dijalankan"
    assert panel.member_11_22.text() == "Belum dijalankan"

    # Set some analysis results in state
    res_11_7_c = AnalysisResult(
        code="11.7-C",
        title="O_Accepted",
        rule="Contains accepted",
        n_cases=1,
        denominator=2,
        percentage=50.0,
        mean_cycle_days=1.0,
        case_ids=["C1"],
    )
    res_11_7_e = AnalysisResult(
        code="11.7-E",
        title="O_Cancelled",
        rule="Ends with cancelled",
        n_cases=1,
        denominator=2,
        percentage=50.0,
        mean_cycle_days=1.0,
        case_ids=["C2"],
    )
    state.set_results("11.7", [res_11_7_c, res_11_7_e])

    res_11_15 = AnalysisResult(
        code="11.15",
        title=">= 2 complete fraud",
        rule="2 occurrences",
        n_cases=0,
        denominator=2,
        percentage=0.0,
        mean_cycle_days=0.0,
        case_ids=[],
    )
    state.set_results("11.15", res_11_15)

    # C1 should match 11.7-C, not 11.15, while 11.18 and 11.22 are not run
    panel.select_case("C1")
    assert "11.7-C" in panel.membership_summary.text()
    assert "Lolos (11.7-C)" in panel.member_11_7.text()
    assert panel.member_11_15.text() == "Tidak lolos"
    assert panel.member_11_18.text() == "Belum dijalankan"
    assert panel.member_11_22.text() == "Belum dijalankan"

    # C2 should match 11.7-E
    panel.select_case("C2")
    assert "11.7-E" in panel.membership_summary.text()
    assert "Lolos (11.7-E)" in panel.member_11_7.text()
    assert panel.member_11_15.text() == "Tidak lolos"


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
