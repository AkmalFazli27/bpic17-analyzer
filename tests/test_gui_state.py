from __future__ import annotations

import pandas as pd
import pytest

pytest.importorskip("PySide6")

from bpic17.gui.state import AppState, DatasetStatus
from bpic17.models import AnalysisResult, LogInfo, OverviewStats


def _result(code: str = "11.18") -> AnalysisResult:
    return AnalysisResult(
        code=code,
        title="Test",
        rule="Rule",
        n_cases=1,
        denominator=2,
        percentage=50.0,
        mean_cycle_days=1.0,
        case_ids=["C1"],
    )


def _log_info() -> LogInfo:
    return LogInfo(
        file_name="sample.xes",
        status="valid",
        n_cases=1,
        n_events=2,
        attributes=["case:concept:name"],
    )


def test_initial_state(qt_app):
    state = AppState()

    assert state.df is None
    assert state.log_info is None
    assert state.overview is None
    assert state.results_by_code == {}
    assert state.dataset_status is DatasetStatus.EMPTY
    assert state.dataset_message == "Belum ada dataset yang dimuat."
    assert not state.has_dataset


def test_set_and_clear_dataset(qt_app):
    state = AppState()
    df = pd.DataFrame({"case:concept:name": ["C1"]})
    info = _log_info()

    state.set_dataset(df, info, message="Dataset siap.")

    assert state.df is df
    assert state.log_info is info
    assert state.dataset_status is DatasetStatus.READY
    assert state.dataset_message == "Dataset siap."
    assert state.has_dataset

    state.clear_dataset()

    assert state.df is None
    assert state.log_info is None
    assert state.dataset_status is DatasetStatus.EMPTY
    assert not state.has_dataset


def test_set_results_accepts_single_and_list(qt_app):
    state = AppState()
    first = _result("11.7-A")
    second = _result("11.7-B")

    state.set_results("11.7", [first, second])
    state.set_results("11.18", first)

    assert state.results_for("11.7") == [first, second]
    assert state.results_for("11.18") == [first]
    assert state.all_results() == [first, second, first]

    state.reset_results()

    assert state.results_by_code == {}
    assert state.all_results() == []


def test_new_dataset_clears_overview_and_results(qt_app):
    state = AppState()
    state.set_overview(
        OverviewStats(
            n_cases=0,
            n_events=0,
            activity_counts=pd.Series(dtype="int64"),
            start_time=None,
            end_time=None,
            mean_cycle_days=None,
            case_durations=pd.DataFrame(),
        )
    )
    state.set_results("11.18", _result())

    state.set_dataset(pd.DataFrame(), _log_info())

    assert state.overview is None
    assert state.results_by_code == {}


def test_dataset_signal_emits_on_status_change(qt_app):
    state = AppState()
    calls: list[bool] = []
    state.dataset_changed.connect(lambda: calls.append(True))

    state.set_dataset_status(DatasetStatus.LOADING, "Memuat...")

    assert calls == [True]
    assert state.dataset_status is DatasetStatus.LOADING
    assert state.dataset_message == "Memuat..."
