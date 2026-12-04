from __future__ import annotations

import pytest

pytest.importorskip("PySide6")

from bpic17.gui.panels import overview_panel as overview_panel_module
from bpic17.gui.panels.overview_panel import OverviewPanel
from bpic17.gui.state import AppState, DatasetStatus
from bpic17.gui.workers import WorkerRunner
from bpic17.models import LogInfo
from tests.gui_helpers import wait_until
from tests.helpers import make_log


def _log_info(df, file_name: str = "sample.xes") -> LogInfo:
    return LogInfo(
        file_name=file_name,
        status="valid",
        n_cases=int(df["case:concept:name"].nunique()),
        n_events=len(df),
        attributes=list(df.columns),
    )


def _first_log():
    return make_log(
        [
            {"case": "C1", "activity": "A", "timestamp": "2020-01-01"},
            {"case": "C1", "activity": "B", "timestamp": "2020-01-03"},
            {"case": "C2", "activity": "A", "timestamp": "2020-01-02"},
        ]
    )


def test_overview_shows_empty_message_without_dataset(qt_app):
    state = AppState()
    panel = OverviewPanel(state, WorkerRunner())
    panel.show()

    assert "belum tersedia" in panel.status_label.text().casefold()
    assert panel.summary_group.isHidden()
    assert panel.tables_tabs.isHidden()
    panel.close()


def test_overview_computes_after_dataset_load(qt_app):
    state = AppState()
    runner = WorkerRunner()
    panel = OverviewPanel(state, runner)
    panel.show()

    df = _first_log()
    state.set_dataset(df, _log_info(df))

    assert wait_until(
        qt_app,
        runner,
        lambda: state.overview is not None,
    )

    assert state.overview.n_cases == 2
    assert state.overview.n_events == 3
    assert panel.cases_value.text() == "2"
    assert panel.events_value.text() == "3"
    assert panel.mean_value.text() == "1.00 hari"
    assert panel.start_value.text() == "1 Jan 2020"
    assert panel.end_value.text() == "3 Jan 2020"
    assert panel.start_value.toolTip().startswith("2020-01-01")
    assert panel.end_value.toolTip().startswith("2020-01-03")
    assert panel.activity_model.rowCount() == 2
    assert panel.duration_model.rowCount() == 2
    assert not panel.summary_group.isHidden()
    assert not panel.tables_tabs.isHidden()
    assert panel.progress_bar.isHidden()
    panel.close()


def test_overview_updates_after_new_dataset(qt_app):
    state = AppState()
    runner = WorkerRunner()
    panel = OverviewPanel(state, runner)
    panel.show()

    first = _first_log()
    state.set_dataset(first, _log_info(first))

    assert wait_until(
        qt_app,
        runner,
        lambda: state.overview is not None,
    )
    assert panel.cases_value.text() == "2"

    second = make_log(
        [
            {"case": "C1", "activity": "A", "timestamp": "2021-01-01"},
            {"case": "C2", "activity": "A", "timestamp": "2021-01-02"},
            {"case": "C3", "activity": "A", "timestamp": "2021-01-03"},
        ]
    )
    state.set_dataset(second, _log_info(second, "second.xes"))

    assert wait_until(
        qt_app,
        runner,
        lambda: (
            state.overview is not None
            and state.overview.n_cases == 3
        ),
    )
    assert panel.cases_value.text() == "3"
    assert panel.duration_model.rowCount() == 3
    panel.close()


def test_overview_clears_when_dataset_fails(qt_app):
    state = AppState()
    runner = WorkerRunner()
    panel = OverviewPanel(state, runner)
    panel.show()

    df = _first_log()
    state.set_dataset(df, _log_info(df))

    assert wait_until(
        qt_app,
        runner,
        lambda: state.overview is not None,
    )

    state.clear_dataset()
    state.set_dataset_status(DatasetStatus.ERROR, "Gagal.")

    assert state.overview is None
    assert panel.cases_value.text() == "-"
    assert panel.summary_group.isHidden()
    assert panel.tables_tabs.isHidden()
    assert "gagal" in panel.status_label.text().casefold()
    panel.close()


def test_overview_shows_error_when_computation_fails(
    qt_app,
    monkeypatch,
):
    def broken_build_overview(df):
        raise ValueError("gagal hitung")

    monkeypatch.setattr(
        overview_panel_module,
        "build_overview",
        broken_build_overview,
    )

    state = AppState()
    runner = WorkerRunner()
    panel = OverviewPanel(state, runner)
    panel.show()

    df = _first_log()
    state.set_dataset(df, _log_info(df))

    assert wait_until(
        qt_app,
        runner,
        lambda: "gagal hitung" in panel.status_label.text(),
    )
    assert state.overview is None
    assert panel.summary_group.isHidden()
    assert panel.cases_value.text() == "-"
    panel.close()
