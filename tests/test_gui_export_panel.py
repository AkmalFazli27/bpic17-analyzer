from __future__ import annotations

import pandas as pd
import pytest

pytest.importorskip("PySide6")

from bpic17.gui.main_window import MainWindow
from bpic17.gui.panels.export_panel import ExportPanel
from bpic17.gui.state import AppState
from bpic17.gui.workers import WorkerRunner
from bpic17.models import AnalysisResult


def _sample_results() -> list[AnalysisResult]:
    evidence = pd.DataFrame(
        [
            {
                "case_id": "C1",
                "activity": "A",
                "timestamp": "2020-01-01",
                "lifecycle": "complete",
                "resource": "User1",
                "position": 0,
                "role": "complete",
            }
        ]
    )
    res1 = AnalysisResult(
        code="11.15",
        title="Fraud >= 2",
        rule="Complete fraud rule",
        n_cases=1,
        denominator=10,
        percentage=10.0,
        mean_cycle_days=5.5,
        case_ids=["C1"],
        evidence=evidence,
        notes=["Test note 1"],
    )
    res2 = AnalysisResult(
        code="11.22",
        title="Cancel then Accept",
        rule="Eventually follows",
        n_cases=2,
        denominator=10,
        percentage=20.0,
        mean_cycle_days=2.0,
        case_ids=["C2", "C3"],
        evidence=None,
        notes=[],
    )
    return [res1, res2]


def test_export_panel_initial_state_disabled(qt_app):
    state = AppState()
    runner = WorkerRunner()
    panel = ExportPanel(state, runner)

    assert not panel.export_summary_button.isEnabled()
    assert not panel.export_cases_button.isEnabled()
    assert not panel.exercise_combo.isEnabled()
    assert panel.exercise_combo.count() == 0
    assert "Belum ada hasil analisis" in panel.status_label.text()


def test_export_panel_enables_when_results_added(qt_app):
    state = AppState()
    runner = WorkerRunner()
    panel = ExportPanel(state, runner)

    results = _sample_results()
    state.set_results("11.15", results[0])
    state.set_results("11.22", results[1])

    assert panel.export_summary_button.isEnabled()
    assert panel.export_cases_button.isEnabled()
    assert panel.exercise_combo.isEnabled()
    assert panel.exercise_combo.count() == 2
    assert "Tersedia 2 hasil analisis" in panel.status_label.text()

    # Selecting result from combo
    current = panel.current_selected_result()
    assert current is not None
    assert current.code == "11.15"


def test_export_summary_to_path(qt_app, tmp_path):
    state = AppState()
    runner = WorkerRunner()
    panel = ExportPanel(state, runner)

    results = _sample_results()
    state.set_results("11.15", results[0])
    state.set_results("11.22", results[1])

    target_csv = tmp_path / "summary_test.csv"
    assert panel.export_summary_to_path(target_csv)
    assert target_csv.exists()

    df = pd.read_csv(target_csv, dtype={"code": str})
    assert len(df) == 2
    assert list(df["code"]) == ["11.15", "11.22"]
    assert "Sukses" in panel.feedback_label.text()


def test_export_cases_to_path(qt_app, tmp_path):
    state = AppState()
    runner = WorkerRunner()
    panel = ExportPanel(state, runner)

    results = _sample_results()
    state.set_results("11.15", results[0])

    target_csv = tmp_path / "cases_with_evidence.csv"
    assert panel.export_cases_to_path(results[0], target_csv, include_evidence=True)
    assert target_csv.exists()

    df = pd.read_csv(target_csv)
    assert len(df) == 1
    assert "case_id" in df.columns
    assert "activity" in df.columns
    assert "Sukses" in panel.feedback_label.text()

    # Without evidence
    target_csv_no_ev = tmp_path / "cases_no_evidence.csv"
    assert panel.export_cases_to_path(results[0], target_csv_no_ev, include_evidence=False)
    df_no_ev = pd.read_csv(target_csv_no_ev)
    assert len(df_no_ev) == 1
    assert "case_id" in df_no_ev.columns
    assert "activity" not in df_no_ev.columns


def test_export_error_handling(qt_app, monkeypatch):
    state = AppState()
    runner = WorkerRunner()
    panel = ExportPanel(state, runner)

    # Empty export attempt
    assert not panel.export_summary_to_path("nowhere.csv")
    assert "Gagal" in panel.feedback_label.text()

    # Simulated exception during export_cases
    results = _sample_results()
    state.set_results("11.15", results[0])

    def mock_fail(result, path, include_evidence=False):
        raise OSError("Disk write error")

    monkeypatch.setattr("bpic17.gui.panels.export_panel.export_cases", mock_fail)
    assert not panel.export_cases_to_path(results[0], "dummy.csv")
    assert "Gagal mengekspor case" in panel.feedback_label.text()
    assert "Disk write error" in panel.last_error


def test_export_panel_main_window_integration(qt_app):
    window = MainWindow()
    assert hasattr(window, "export_panel")
    assert window.export_panel.state is window.state
    assert window.export_panel.runner is window.worker_runner
    window.close()
