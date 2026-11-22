from __future__ import annotations

import pandas as pd
import pytest

pytest.importorskip("PySide6")

from bpic17.gui.widgets.result_panel import ResultPanel
from bpic17.models import AnalysisResult


def _sample_result(with_evidence: bool = True) -> AnalysisResult:
    evidence = (
        pd.DataFrame(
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
        if with_evidence
        else None
    )
    return AnalysisResult(
        code="11.15",
        title="Sample Title",
        rule="Sample rule for testing",
        n_cases=5,
        denominator=100,
        percentage=5.0,
        mean_cycle_days=12.34,
        case_ids=["C1", "C2"],
        evidence=evidence,
        notes=["First note", "Second note"],
    )


def test_result_panel_initial_empty(qt_app):
    panel = ResultPanel()
    assert panel.result is None
    assert panel.cases_value.text() == "-"
    assert panel.denominator_value.text() == "-"
    assert panel.percentage_value.text() == "-"
    assert panel.mean_cycle_value.text() == "-"
    assert panel.notes_group.isHidden()
    assert panel.evidence_table.isHidden()


def test_result_panel_set_result_with_evidence(qt_app):
    panel = ResultPanel()
    res = _sample_result(with_evidence=True)
    panel.set_result(res)

    assert panel.result is res
    assert "[11.15]" in panel.title_label.text()
    assert "Sample Title" in panel.title_label.text()
    assert "Sample rule" in panel.rule_label.text()
    assert panel.cases_value.text() == "5"
    assert panel.denominator_value.text() == "100"
    assert "5.00%" in panel.percentage_value.text()
    assert "12.34 hari" in panel.mean_cycle_value.text()

    assert not panel.notes_group.isHidden()
    assert "First note" in panel.notes_edit.toPlainText()

    assert not panel.evidence_table.isHidden()
    assert "1 baris evidence" in panel.evidence_count_label.text()
    assert panel.evidence_model.rowCount() == 1


def test_result_panel_set_result_without_evidence_and_none_values(qt_app):
    panel = ResultPanel()
    res = AnalysisResult(
        code="",
        title="No Code Title",
        rule="No rule",
        n_cases=0,
        denominator=0,
        percentage=None,
        mean_cycle_days=None,
        case_ids=[],
        evidence=None,
        notes=[],
    )
    panel.set_result(res)

    assert panel.title_label.text() == "No Code Title"
    assert panel.percentage_value.text() == "-"
    assert panel.mean_cycle_value.text() == "-"
    assert panel.notes_group.isHidden()
    assert panel.evidence_table.isHidden()


def test_result_panel_clear(qt_app):
    panel = ResultPanel()
    panel.set_result(_sample_result(with_evidence=True))
    assert panel.result is not None

    panel.clear()
    assert panel.result is None
    assert panel.cases_value.text() == "-"
    assert panel.evidence_table.isHidden()
