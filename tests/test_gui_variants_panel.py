from __future__ import annotations

import pytest

pytest.importorskip("PySide6")

from bpic17.gui.panels.variants_panel import VariantsPanel
from bpic17.gui.state import AppState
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


def _sample_log():
    return make_log(
        [
            {"case": "C1", "activity": "A", "timestamp": "2020-01-01"},
            {"case": "C1", "activity": "B", "timestamp": "2020-01-02"},
            {"case": "C2", "activity": "A", "timestamp": "2020-01-03"},
            {"case": "C2", "activity": "B", "timestamp": "2020-01-04"},
            {"case": "C3", "activity": "A", "timestamp": "2020-01-05"},
            {"case": "C3", "activity": "C", "timestamp": "2020-01-06"},
        ]
    )


def test_variants_panel_empty_state(qt_app):
    state = AppState()
    panel = VariantsPanel(state, WorkerRunner())
    panel.show()
    qt_app.processEvents()

    assert not panel.empty_state.isHidden()
    assert panel.summary_group.isHidden()
    assert panel.splitter.isHidden()
    panel.close()


def test_variants_panel_renders_variants_and_search(qt_app):
    state = AppState()
    runner = WorkerRunner()
    panel = VariantsPanel(state, runner)
    panel.show()

    df = _sample_log()
    state.set_dataset(df, _log_info(df))

    assert wait_until(
        qt_app,
        runner,
        lambda: panel.variant_model.rowCount() == 2,
    )
    assert panel.total_variants_value.text() == "2"
    assert panel.top_variant_value.text() == "2"
    assert panel.steps_list.count() == 2
    assert panel.cases_list.count() == 2

    panel.search_input.setText("C")
    qt_app.processEvents()
    assert panel.variant_model.rowCount() == 1
    assert "C" in panel.steps_list.item(1).text()

    state.clear_dataset()
    qt_app.processEvents()
    assert panel.total_variants_value.text() == "-"
    assert panel.summary_group.isHidden()
    panel.close()
