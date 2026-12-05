from __future__ import annotations

import os
import subprocess
import sys
from dataclasses import fields
from pathlib import Path

import pytest

from bpic17.models import MetricValue, ModelResult, PreparedLog, QualityReport

REPO = Path(__file__).resolve().parents[1]


def test_prepared_log_fields():
    names = [f.name for f in fields(PreparedLog)]
    assert names == ["log", "signature", "n_cases", "n_events", "warnings"]
    prepared = PreparedLog(log=object(), signature="abc", n_cases=2, n_events=5)
    assert prepared.warnings == []


def test_model_result_fields():
    names = [f.name for f in fields(ModelResult)]
    assert names == [
        "algorithm",
        "params",
        "net",
        "im",
        "fm",
        "n_cases",
        "n_events",
        "discovery_seconds",
        "pm4py_version",
        "data_signature",
    ]


def test_metric_value_ok_and_na():
    ok = MetricValue.ok(0.75, seconds=0.1)
    assert (ok.value, ok.status, ok.reason, ok.seconds) == (0.75, "ok", None, 0.1)
    na = MetricValue.na("metrik gagal dihitung")
    assert (na.value, na.status, na.reason, na.seconds) == (
        None,
        "na",
        "metrik gagal dihitung",
        None,
    )


def test_metric_value_rejects_bad_status():
    with pytest.raises(ValueError):
        MetricValue(value=1.0, status="unknown")


def test_metric_value_na_requires_reason():
    with pytest.raises(ValueError):
        MetricValue(value=None, status="na")
    with pytest.raises(ValueError):
        MetricValue(value=None, status="na", reason="   ")


def test_quality_report_fields_and_defaults():
    na = MetricValue.na("tidak tersedia")
    report = QualityReport(
        soundness=MetricValue.ok(True),
        fitness=na,
        precision=na,
        generalization=na,
        simplicity=na,
    )
    assert report.diagnostics is None
    assert [f.name for f in fields(QualityReport)] == [
        "soundness",
        "fitness",
        "precision",
        "generalization",
        "simplicity",
        "diagnostics",
    ]


def test_models_import_does_not_load_pm4py_or_pyside():
    env = dict(os.environ)
    env["PYTHONPATH"] = str(REPO / "src")
    code = (
        "import sys, bpic17.models; "
        "assert 'pm4py' not in sys.modules, 'pm4py imported'; "
        "assert 'PySide6' not in sys.modules, 'PySide6 imported'"
    )
    result = subprocess.run(
        [sys.executable, "-c", code],
        cwd=REPO,
        env=env,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
