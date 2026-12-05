from __future__ import annotations

import pytest

pytest.importorskip("PySide6")

from bpic17.gui.widgets.quality_card import QualityCard
from bpic17.mining._contract import (
    MetricValue,
    ModelResult,
    QualityReport,
)


def _report() -> QualityReport:
    return QualityReport(
        soundness=MetricValue(True, "ok", None, 0.001),
        fitness=MetricValue(0.98765, "ok", None, 0.002),
        precision=MetricValue(
            None,
            "na",
            "Nilai precision tidak valid (NaN/inf).",
            0.0,
        ),
        generalization=MetricValue(0.5, "ok", None, 0.003),
        simplicity=MetricValue(0.25, "ok", None, 0.004),
        diagnostics={"dead_tasks": [], "pesan": "model diperiksa"},
    )


def _model() -> ModelResult:
    return ModelResult(
        algorithm="inductive_miner",
        params={},
        net=None,
        im=None,
        fm=None,
        n_cases=3,
        n_events=8,
        discovery_seconds=0.1,
        pm4py_version="2.7.test",
        data_signature="sig",
    )


def test_quality_card_renders_mixed_values_and_na(qt_app):
    card = QualityCard()
    card.set_report(_report(), _model())

    assert card.report is not None
    assert card.soundness_badge.text() == "Sound"
    assert card.soundness_badge.property("state") == "pass"

    assert card.fitness_card.value_label.text() == "0.988"
    assert card.generalization_card.value_label.text() == "0.500"
    assert card.simplicity_card.value_label.text() == "0.250"

    assert card.precision_card.value_label.text() == "N/A"
    assert not card.precision_card.subtitle_label.isHidden()
    assert "NaN" in card.precision_card.subtitle_label.text()

    assert "inductive_miner" in card.meta_label.text()
    assert "Case: 3" in card.meta_label.text()
    assert "Event: 8" in card.meta_label.text()
    assert "2.7.test" in card.meta_label.text()

    assert not card.diagnostics_banner.isHidden()
    assert "dead_tasks" in card.diagnostics_banner.detail_edit.toPlainText()


def test_quality_card_tooltips_include_pm4py_functions(qt_app):
    card = QualityCard()

    for name in ("fitness", "precision", "generalization", "simplicity"):
        tooltip = card.metric_cards[name].toolTip()
        assert "PM4Py: pm4py." in tooltip
    assert "pm4py.check_soundness" in card.soundness_badge.toolTip()


@pytest.mark.parametrize(
    ("metric", "expected_text", "expected_state"),
    [
        (MetricValue(False, "ok", None, 0.0), "Not Sound", "fail"),
        (MetricValue(None, "na", "Tidak dapat diperiksa.", 0.0), "N/A", "pending"),
    ],
)
def test_quality_card_soundness_states(
    qt_app,
    metric: MetricValue,
    expected_text: str,
    expected_state: str,
):
    card = QualityCard()
    report = _report()
    report.soundness = metric

    card.set_report(report, _model())

    assert card.soundness_badge.text() == expected_text
    assert card.soundness_badge.property("state") == expected_state


def test_quality_card_busy_state(qt_app):
    card = QualityCard()

    assert card.busy_bar.isHidden()
    card.set_busy(True)
    assert card.is_busy
    assert not card.busy_bar.isHidden()
    assert "Menghitung" in card.busy_label.text()

    card.set_busy(False)
    assert not card.is_busy
    assert card.busy_bar.isHidden()
    assert card.busy_label.isHidden()


def test_quality_card_clear(qt_app):
    card = QualityCard()
    card.set_report(_report(), _model())
    card.set_busy(True)

    card.clear()

    assert card.report is None
    assert card.soundness_badge.text() == "N/A"
    assert card.soundness_badge.property("state") == "pending"
    assert card.fitness_card.value_label.text() == "-"
    assert card.precision_card.value_label.text() == "-"
    assert card.precision_card.subtitle_label.isHidden()
    assert card.meta_label.text() == "-"
    assert card.diagnostics_banner.isHidden()
    assert not card.is_busy
    assert card.busy_bar.isHidden()
