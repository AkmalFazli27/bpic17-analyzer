from __future__ import annotations

import math
import time

import pandas as pd
import pm4py
import pytest
from pm4py.objects.log.obj import EventLog

from bpic17.mining import quality as quality_module
from bpic17.mining._contract import ModelResult, PreparedLog
from bpic17.mining.quality import evaluate_quality


def _stuck_soundness(net, im, fm):
    time.sleep(60)
    return True, {}


def _stuck_precision(log, net, im, fm):
    time.sleep(60)
    return 1.0


def _sample_dataframe() -> pd.DataFrame:
    rows = [
        ("C1", "A", "2020-01-01 09:00:00"),
        ("C1", "B", "2020-01-01 10:00:00"),
        ("C1", "C", "2020-01-01 11:00:00"),
        ("C2", "A", "2020-01-02 09:00:00"),
        ("C2", "B", "2020-01-02 10:00:00"),
        ("C2", "C", "2020-01-02 11:00:00"),
        ("C3", "A", "2020-01-03 09:00:00"),
        ("C3", "C", "2020-01-03 10:00:00"),
    ]
    return pd.DataFrame(
        [
            {
                "case:concept:name": case_id,
                "concept:name": activity,
                "time:timestamp": pd.Timestamp(timestamp),
            }
            for case_id, activity, timestamp in rows
        ]
    )


def _prepared_and_model() -> tuple[PreparedLog, ModelResult]:
    dataframe = _sample_dataframe()
    log = pm4py.convert_to_event_log(dataframe)
    net, im, fm = pm4py.discover_petri_net_inductive(dataframe)
    prepared = PreparedLog(
        log=log,
        signature="synthetic-quality-test",
        n_cases=len(log),
        n_events=sum(len(trace) for trace in log),
        warnings=[],
    )
    model = ModelResult(
        algorithm="inductive_miner",
        params={},
        net=net,
        im=im,
        fm=fm,
        n_cases=len(log),
        n_events=prepared.n_events,
        discovery_seconds=0.0,
        pm4py_version=pm4py.__version__,
        data_signature="synthetic-quality-test",
    )
    return prepared, model


def test_evaluate_quality_fills_all_five_metrics():
    prepared, model = _prepared_and_model()

    report = evaluate_quality(prepared, model)

    assert report.soundness.status == "ok"
    assert report.soundness.value is True
    assert isinstance(report.diagnostics, dict)

    for name in ("fitness", "precision", "generalization", "simplicity"):
        metric = getattr(report, name)
        assert metric.status == "ok", (name, metric.reason)
        assert metric.value is not None
        assert math.isfinite(float(metric.value))
        assert 0.0 <= float(metric.value) <= 1.0
        assert metric.seconds is not None
        assert metric.seconds >= 0.0
        assert metric.reason is None


def test_check_soundness_tuple_false_is_not_sound(monkeypatch):
    prepared, model = _prepared_and_model()
    diagnostics = {"dead_tasks": ["contoh"], "pesan": "tidak sound"}

    monkeypatch.setattr(
        pm4py,
        "check_soundness",
        lambda net, im, fm: (False, diagnostics),
    )

    report = evaluate_quality(prepared, model)

    assert report.soundness.status == "ok"
    assert report.soundness.value is False
    assert report.diagnostics == diagnostics


def test_fitness_exception_becomes_na_without_zero(monkeypatch):
    prepared, model = _prepared_and_model()

    def broken_fitness(log, net, im, fm):
        raise RuntimeError("replay gagal")

    monkeypatch.setattr(pm4py, "fitness_token_based_replay", broken_fitness)

    report = evaluate_quality(prepared, model)

    assert report.fitness.status == "na"
    assert report.fitness.value is None
    assert "fitness" in report.fitness.reason.lower()
    assert "replay gagal" in report.fitness.reason

    assert report.precision.status == "ok"
    assert report.generalization.status == "ok"
    assert report.simplicity.status == "ok"


def test_nan_metric_becomes_na_without_zero(monkeypatch):
    prepared, model = _prepared_and_model()

    monkeypatch.setattr(
        pm4py,
        "precision_token_based_replay",
        lambda log, net, im, fm: float("nan"),
    )

    report = evaluate_quality(prepared, model)

    assert report.precision.status == "na"
    assert report.precision.value is None
    assert "nan" in report.precision.reason.lower()
    assert report.fitness.status == "ok"
    assert report.generalization.status == "ok"
    assert report.simplicity.status == "ok"


def test_fitness_without_log_fitness_key_is_na(monkeypatch):
    prepared, model = _prepared_and_model()

    monkeypatch.setattr(
        pm4py,
        "fitness_token_based_replay",
        lambda log, net, im, fm: {"average_trace_fitness": 1.0},
    )

    report = evaluate_quality(prepared, model)

    assert report.fitness.status == "na"
    assert report.fitness.value is None
    assert "log_fitness" in report.fitness.reason


def test_empty_log_marks_log_based_metrics_na():
    _, model = _prepared_and_model()
    prepared = PreparedLog(
        log=EventLog([]),
        signature="empty",
        n_cases=0,
        n_events=0,
        warnings=[],
    )

    report = evaluate_quality(prepared, model)

    for name in ("fitness", "precision", "generalization"):
        metric = getattr(report, name)
        assert metric.status == "na"
        assert metric.value is None
        assert metric.reason

    assert report.soundness.status == "ok"
    assert report.simplicity.status == "ok"


def test_missing_model_marks_all_metrics_na():
    prepared, _ = _prepared_and_model()
    model = ModelResult(
        algorithm="",
        params={},
        net=None,
        im=None,
        fm=None,
        n_cases=0,
        n_events=0,
        discovery_seconds=0.0,
        pm4py_version=pm4py.__version__,
        data_signature="",
    )

    report = evaluate_quality(prepared, model)

    for name in (
        "soundness",
        "fitness",
        "precision",
        "generalization",
        "simplicity",
    ):
        metric = getattr(report, name)
        assert metric.status == "na"
        assert metric.value is None
        assert metric.reason


def test_skip_soundness_and_precision_returns_fast_na():
    prepared, model = _prepared_and_model()

    report = evaluate_quality(
        prepared,
        model,
        include_soundness=False,
        include_precision=False,
    )

    assert report.soundness.status == "na"
    assert report.soundness.value is None
    assert "dilewati" in report.soundness.reason.lower()
    assert report.precision.status == "na"
    assert report.precision.value is None
    assert "dilewati" in report.precision.reason.lower()


def test_soundness_timeout_subprocess_completes_or_times_out_cleanly():
    prepared, model = _prepared_and_model()

    report = evaluate_quality(prepared, model, soundness_timeout=15.0)

    assert report.fitness.status == "ok"
    assert report.precision.status == "ok"
    assert report.generalization.status == "ok"
    assert report.simplicity.status == "ok"
    assert report.soundness.status == "ok"
    assert report.soundness.value is True


def test_soundness_timeout_returns_na_without_affecting_other_metrics(monkeypatch):
    prepared, model = _prepared_and_model()
    monkeypatch.setattr(pm4py, "check_soundness", _stuck_soundness)
    monkeypatch.setattr(quality_module, "SOUNDNESS_TIMEOUT_SECONDS", 1.5)

    start = time.perf_counter()
    report = evaluate_quality(prepared, model)
    elapsed = time.perf_counter() - start

    assert elapsed < 30.0
    assert report.soundness.status == "na"
    assert report.soundness.value is None
    assert report.soundness.reason is not None
    assert "batas waktu" in report.soundness.reason.lower()
    assert report.diagnostics is None

    for name in ("fitness", "precision", "generalization", "simplicity"):
        metric = getattr(report, name)
        assert metric.status == "ok", (name, metric.reason)
        assert metric.value is not None


def test_metric_timeout_returns_na_without_affecting_other_metrics(monkeypatch):
    prepared, model = _prepared_and_model()
    monkeypatch.setattr(pm4py, "precision_token_based_replay", _stuck_precision)
    monkeypatch.setattr(
        pm4py, "fitness_token_based_replay", lambda log, net, im, fm: {"log_fitness": 0.9}
    )
    monkeypatch.setattr(pm4py, "generalization_tbr", lambda log, net, im, fm: 0.8)
    monkeypatch.setattr(pm4py, "simplicity_petri_net", lambda net, im, fm: 0.7)
    monkeypatch.setattr(pm4py, "check_soundness", lambda net, im, fm: (True, {}))
    monkeypatch.setattr(quality_module, "METRIC_TIMEOUT_SECONDS", 1.5)

    start = time.perf_counter()
    report = evaluate_quality(prepared, model)
    elapsed = time.perf_counter() - start

    assert elapsed < 15.0
    assert report.precision.status == "na"
    assert report.precision.value is None
    assert report.precision.reason is not None
    assert "precision" in report.precision.reason.lower()
    assert "batas waktu" in report.precision.reason.lower()

    assert report.soundness.status == "ok"
    assert report.soundness.value is True
    assert report.fitness.status == "ok"
    assert report.generalization.status == "ok"
    assert report.simplicity.status == "ok"


def test_metrics_execute_in_parallel(monkeypatch):
    prepared, model = _prepared_and_model()

    def _slow_fitness(log, net, im, fm):
        time.sleep(0.5)
        return {"log_fitness": 0.9}

    def _slow_precision(log, net, im, fm):
        time.sleep(0.5)
        return 0.8

    def _slow_generalization(log, net, im, fm):
        time.sleep(0.5)
        return 0.7

    monkeypatch.setattr(pm4py, "fitness_token_based_replay", _slow_fitness)
    monkeypatch.setattr(pm4py, "precision_token_based_replay", _slow_precision)
    monkeypatch.setattr(pm4py, "generalization_tbr", _slow_generalization)
    monkeypatch.setattr(pm4py, "simplicity_petri_net", lambda net, im, fm: 0.6)
    monkeypatch.setattr(pm4py, "check_soundness", lambda net, im, fm: (True, {}))

    start = time.perf_counter()
    report = evaluate_quality(prepared, model)
    elapsed = time.perf_counter() - start

    # Sequential execution of 3 x 0.5s would take >= 1.5s; parallel takes ~0.5s.
    assert elapsed < 1.2
    assert report.fitness.status == "ok"
    assert report.precision.status == "ok"
    assert report.generalization.status == "ok"
