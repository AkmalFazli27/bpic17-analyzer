from __future__ import annotations

import time
import pandas as pd
import pytest

pytest.importorskip("PySide6")

from bpic17.gui.main_window import MainWindow
from bpic17.gui.panels.ex_11_7_panel import Ex117Panel
from bpic17.gui.panels.ex_11_15_panel import Ex1115Panel
from bpic17.gui.panels.ex_11_18_panel import Ex1118Panel
from bpic17.gui.panels.ex_11_22_panel import Ex1122Panel
from bpic17.gui.state import AppState
from bpic17.gui.workers import WorkerRunner
from bpic17.models import AnalysisResult, LogInfo
from tests.gui_helpers import wait_until
from tests.helpers import make_log


def _log_info(df: pd.DataFrame, file_name: str = "test.xes") -> LogInfo:
    return LogInfo(
        file_name=file_name,
        status="valid",
        n_cases=int(df["case:concept:name"].nunique()) if not df.empty else 0,
        n_events=len(df),
        attributes=list(df.columns),
    )


# --- Tests for Ex117Panel ---

def test_ex_11_7_panel_empty_dataset(qt_app):
    state = AppState()
    runner = WorkerRunner()
    panel = Ex117Panel(state, runner)

    assert not panel.run_button.isEnabled()
    assert "Belum ada dataset" in panel.status_label.text()

    panel.run_analysis()
    assert "Dataset belum tersedia" in panel.status_label.text()


def test_ex_11_7_panel_successful_run_and_rendering(qt_app):
    state = AppState()
    runner = WorkerRunner()
    panel = Ex117Panel(state, runner)

    df = make_log(
        [
            {"case": "C1", "activity": "O_Accepted", "timestamp": "2020-01-01"},
            {"case": "C1", "activity": "O_Cancelled", "timestamp": "2020-01-02"},
            {"case": "C2", "activity": "O_Refused", "timestamp": "2020-01-01"},
        ]
    )
    state.set_dataset(df, _log_info(df))

    assert panel.run_button.isEnabled()
    assert "Klik 'Jalankan Analisis'" in panel.status_label.text()

    panel.show()
    panel.run_analysis()
    assert panel.is_running
    assert not panel.run_button.isEnabled()
    assert not panel.progress_bar.isHidden()

    assert wait_until(qt_app, runner, lambda: not panel.is_running)
    assert not panel.progress_bar.isVisible()
    assert panel.run_button.isEnabled()
    assert "selesai" in panel.status_label.text().casefold()

    # Results must be saved in state
    results = state.results_for("11.7")
    assert len(results) == 5
    codes = [r.code for r in results]
    assert "11.7-A" in codes
    assert "11.7-C" in codes

    # ResultPanel tabs must be rendered
    panel_c = panel.result_panels["11.7-C"]
    assert panel_c.cases_value.text() == "1"


def test_ex_11_7_panel_empty_log(qt_app):
    state = AppState()
    runner = WorkerRunner()
    panel = Ex117Panel(state, runner)

    df = make_log([])
    state.set_dataset(df, _log_info(df))
    panel.run_analysis()

    assert wait_until(qt_app, runner, lambda: not panel.is_running)
    assert "selesai" in panel.status_label.text().casefold()
    assert len(state.results_for("11.7")) == 5


def test_exercise_activity_choices_change_analysis_on_generic_log(qt_app):
    state = AppState()
    panel = Ex1122Panel(state)
    df = make_log(
        [
            {"case": "C1", "activity": "Masuk", "timestamp": "2020-01-01"},
            {"case": "C1", "activity": "Selesai", "timestamp": "2020-01-02"},
            {"case": "C2", "activity": "Selesai", "timestamp": "2020-01-01"},
        ]
    )
    state.set_dataset(df, _log_info(df))
    before = panel.shell.activity_fields["before"]
    after = panel.shell.activity_fields["after"]
    assert [before.itemText(index) for index in range(before.count())] == ["Masuk", "Selesai"]
    after.setCurrentText("Selesai")
    panel.run_button.click()
    assert wait_until(qt_app, panel.runner, lambda: not panel.is_running)
    assert state.results_for("11.22")[0].case_ids == ["C1"]

    before.setCurrentText("Selesai")
    after.setCurrentText("Masuk")
    assert state.results_for("11.22") == []
    panel.run_button.click()
    assert wait_until(qt_app, panel.runner, lambda: not panel.is_running)
    assert state.results_for("11.22")[0].case_ids == []
    panel.close()


def test_ex_11_7_panel_worker_error(qt_app):
    state = AppState()
    runner = WorkerRunner()

    def failing_fn(df):
        raise ValueError("Backend test failure!")

    panel = Ex117Panel(state, runner, analysis_fn=failing_fn)
    df = make_log([{"case": "C1", "activity": "A", "timestamp": "2020-01-01"}])
    state.set_dataset(df, _log_info(df))

    panel.run_analysis()
    assert wait_until(qt_app, runner, lambda: not panel.is_running)
    assert panel.run_button.isEnabled()
    assert "gagal" in panel.status_label.text().casefold()
    assert "Backend test failure!" in panel.last_error


def test_ex_11_7_panel_outdated_worker_on_dataset_change(qt_app):
    state = AppState()
    runner = WorkerRunner()

    def slow_fn(df):
        time.sleep(0.15)
        return [
            AnalysisResult(
                code="11.7-A",
                title="Stale",
                rule="Old",
                n_cases=999,
                denominator=999,
                percentage=100.0,
                mean_cycle_days=1.0,
                case_ids=["OLD"],
            )
        ]

    panel = Ex117Panel(state, runner, analysis_fn=slow_fn)
    df1 = make_log([{"case": "C1", "activity": "A", "timestamp": "2020-01-01"}])
    state.set_dataset(df1, _log_info(df1))

    panel.run_analysis()
    assert panel.is_running

    # Change dataset while worker is computing
    df2 = make_log([{"case": "C2", "activity": "B", "timestamp": "2020-01-02"}])
    state.set_dataset(df2, _log_info(df2))

    # Wait for the worker thread to finish
    runner.wait_for_done(2000)
    qt_app.processEvents()

    # The stale results from df1 must NOT have overwritten state or panel
    assert state.results_for("11.7") == []
    assert panel.result_panels["11.7-A"].cases_value.text() == "-"


# --- Tests for Ex1115Panel ---

def test_ex_11_15_panel_successful_run_and_rendering(qt_app):
    state = AppState()
    runner = WorkerRunner()
    panel = Ex1115Panel(state, runner)

    df = make_log(
        [
            {
                "case": "C1",
                "activity": "W_Assess Potential Fraud",
                "timestamp": "2020-01-01 09:00:00",
                "lifecycle": "complete",
            },
            {
                "case": "C1",
                "activity": "W_Assess Potential Fraud",
                "timestamp": "2020-01-01 10:00:00",
                "lifecycle": "complete",
            },
            {
                "case": "C2",
                "activity": "W_Assess Potential Fraud",
                "timestamp": "2020-01-01 09:00:00",
                "lifecycle": "complete",
            },
        ]
    )
    state.set_dataset(df, _log_info(df))

    panel.run_analysis()
    assert wait_until(qt_app, runner, lambda: not panel.is_running)

    assert "selesai" in panel.status_label.text().casefold()
    results = state.results_for("11.15")
    assert len(results) == 1
    assert results[0].n_cases == 1
    assert panel.result_panel.cases_value.text() == "1"
    assert panel.result_panel.denominator_value.text() == "2"


def test_ex_11_15_panel_worker_error(qt_app):
    state = AppState()
    runner = WorkerRunner()

    def failing_fn(df):
        raise RuntimeError("11.15 failure")

    panel = Ex1115Panel(state, runner, analysis_fn=failing_fn)
    df = make_log([{"case": "C1", "activity": "A", "timestamp": "2020-01-01"}])
    state.set_dataset(df, _log_info(df))

    panel.run_analysis()
    assert wait_until(qt_app, runner, lambda: not panel.is_running)
    assert "gagal" in panel.status_label.text().casefold()
    assert "11.15 failure" in panel.last_error


def test_ex_11_15_panel_outdated_worker_ignored(qt_app):
    state = AppState()
    runner = WorkerRunner()

    def slow_fn(df):
        time.sleep(0.15)
        return AnalysisResult(
            code="11.15",
            title="Stale",
            rule="Old",
            n_cases=777,
            denominator=777,
            percentage=100.0,
            mean_cycle_days=1.0,
            case_ids=["OLD"],
        )

    panel = Ex1115Panel(state, runner, analysis_fn=slow_fn)
    df1 = make_log([{"case": "C1", "activity": "A", "timestamp": "2020-01-01"}])
    state.set_dataset(df1, _log_info(df1))

    panel.run_analysis()
    assert panel.is_running

    state.clear_dataset()
    runner.wait_for_done(2000)
    qt_app.processEvents()

    assert state.results_for("11.15") == []
    assert panel.result_panel.cases_value.text() == "-"


# --- Tests for Ex1118Panel ---

def test_ex_11_18_panel_successful_run_and_rendering(qt_app, fraud_same_resource_log):
    state = AppState()
    runner = WorkerRunner()
    panel = Ex1118Panel(state, runner)

    df = fraud_same_resource_log
    state.set_dataset(df, _log_info(df))

    panel.run_analysis()
    assert wait_until(qt_app, runner, lambda: not panel.is_running)

    assert "selesai" in panel.status_label.text().casefold()
    results = state.results_for("11.18")
    assert len(results) == 1
    assert results[0].n_cases == 1
    assert panel.result_panel.cases_value.text() == "1"


def test_ex_11_18_panel_worker_error(qt_app):
    state = AppState()
    runner = WorkerRunner()

    def failing_fn(df):
        raise KeyError("11.18 error")

    panel = Ex1118Panel(state, runner, analysis_fn=failing_fn)
    df = make_log([{"case": "C1", "activity": "A", "timestamp": "2020-01-01"}])
    state.set_dataset(df, _log_info(df))

    panel.run_analysis()
    assert wait_until(qt_app, runner, lambda: not panel.is_running)
    assert "gagal" in panel.status_label.text().casefold()


# --- Tests for Ex1122Panel ---

def test_ex_11_22_panel_successful_run_and_rendering(qt_app, cancel_then_accepted_log):
    state = AppState()
    runner = WorkerRunner()
    panel = Ex1122Panel(state, runner)

    df = cancel_then_accepted_log
    state.set_dataset(df, _log_info(df))

    panel.run_analysis()
    assert wait_until(qt_app, runner, lambda: not panel.is_running)

    assert "selesai" in panel.status_label.text().casefold()
    results = state.results_for("11.22")
    assert len(results) == 1
    assert results[0].n_cases == 1
    assert panel.result_panel.cases_value.text() == "1"
    assert panel.result_panel.percentage_value.text() == "100.00%"


def test_ex_11_22_panel_worker_error(qt_app):
    state = AppState()
    runner = WorkerRunner()

    def failing_fn(df):
        raise ValueError("11.22 failed")

    panel = Ex1122Panel(state, runner, analysis_fn=failing_fn)
    df = make_log([{"case": "C1", "activity": "A", "timestamp": "2020-01-01"}])
    state.set_dataset(df, _log_info(df))

    panel.run_analysis()
    assert wait_until(qt_app, runner, lambda: not panel.is_running)
    assert "gagal" in panel.status_label.text().casefold()


# --- Integration test with MainWindow ---

def test_main_window_integration_with_analysis_panels(qt_app):
    window = MainWindow()
    assert hasattr(window, "ex_11_7_panel")
    assert hasattr(window, "ex_11_15_panel")
    assert hasattr(window, "ex_11_18_panel")
    assert hasattr(window, "ex_11_22_panel")

    # They must share the same AppState and WorkerRunner
    assert window.ex_11_7_panel.state is window.state
    assert window.ex_11_15_panel.state is window.state
    assert window.ex_11_18_panel.state is window.state
    assert window.ex_11_22_panel.state is window.state

    assert window.ex_11_7_panel.runner is window.worker_runner
    assert window.ex_11_15_panel.runner is window.worker_runner

    # Load dataset into main window
    df = make_log(
        [
            {"case": "C1", "activity": "O_Accepted", "timestamp": "2020-01-01"},
            {"case": "C1", "activity": "O_Cancelled", "timestamp": "2020-01-02"},
        ]
    )
    window.state.set_dataset(df, _log_info(df))

    # All run buttons must be enabled
    assert window.ex_11_7_panel.run_button.isEnabled()
    assert window.ex_11_15_panel.run_button.isEnabled()
    assert window.ex_11_18_panel.run_button.isEnabled()
    assert window.ex_11_22_panel.run_button.isEnabled()

    window.close()
