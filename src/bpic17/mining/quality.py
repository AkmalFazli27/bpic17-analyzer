"""Soundness and quality evaluation backed by PM4Py.

This module is intentionally GUI-free so it can run inside the existing
``AnalysisWorker`` thread. Every metric is evaluated independently: one
failure must never erase the others or be reported as a misleading zero.
"""

from __future__ import annotations

import math
import time
from typing import Any

import pm4py

from bpic17.mining._contract import (
    MetricValue,
    ModelResult,
    PreparedLog,
    QualityReport,
)

_EMPTY_LOG_REASON = (
    "Log kosong, sehingga metrik yang membutuhkan log tidak dapat dihitung."
)
_MISSING_MODEL_REASON = (
    "Model Petri net, initial marking, atau final marking tidak tersedia."
)


def _elapsed(start: float) -> float:
    return time.perf_counter() - start


def _na(reason: str, seconds: float = 0.0) -> MetricValue:
    return MetricValue(value=None, status="na", reason=reason, seconds=seconds)


def _exception_reason(label: str, exc: Exception) -> str:
    detail = str(exc).strip()
    if detail:
        return f"Gagal menghitung {label}: {type(exc).__name__}: {detail}"
    return f"Gagal menghitung {label}: {type(exc).__name__}."


def _missing_model_reason(model: ModelResult | None) -> str | None:
    if model is None:
        return _MISSING_MODEL_REASON
    if any(
        getattr(model, attribute, None) is None
        for attribute in ("net", "im", "fm")
    ):
        return _MISSING_MODEL_REASON
    return None


def _log_is_empty(prepared: PreparedLog | None) -> bool:
    if prepared is None:
        return True
    log = getattr(prepared, "log", None)
    if log is None:
        return True
    try:
        if len(log) == 0:
            return True
    except TypeError:
        pass
    n_events = getattr(prepared, "n_events", None)
    if isinstance(n_events, int) and n_events <= 0:
        return True
    return False


def _log_metric_unavailable(
    prepared: PreparedLog | None,
    model: ModelResult | None,
) -> str | None:
    missing = _missing_model_reason(model)
    if missing is not None:
        return missing
    if _log_is_empty(prepared):
        return _EMPTY_LOG_REASON
    return None


def _metric_from_number(
    raw: Any,
    label: str,
    start: float,
) -> MetricValue:
    seconds = _elapsed(start)
    try:
        value = float(raw)
    except (TypeError, ValueError):
        return _na(
            f"{label} tidak mengembalikan angka yang valid.",
            seconds,
        )
    if not math.isfinite(value):
        return _na(f"Nilai {label} tidak valid (NaN/inf).", seconds)
    return MetricValue(value=value, status="ok", reason=None, seconds=seconds)


def _evaluate_soundness(
    model: ModelResult | None,
) -> tuple[MetricValue, dict | None]:
    start = time.perf_counter()
    missing = _missing_model_reason(model)
    if missing is not None:
        return _na(missing), None

    try:
        raw = pm4py.check_soundness(model.net, model.im, model.fm)
    except Exception as exc:
        return _na(_exception_reason("soundness", exc), _elapsed(start)), None

    diagnostics: dict | None = None
    if isinstance(raw, tuple):
        if not raw:
            return (
                _na(
                    "Pemeriksaan soundness tidak mengembalikan status.",
                    _elapsed(start),
                ),
                None,
            )
        status = raw[0]
        if len(raw) > 1 and isinstance(raw[1], dict):
            diagnostics = raw[1]
    elif isinstance(raw, bool):
        status = raw
    else:
        return (
            _na(
                "Bentuk keluaran pemeriksaan soundness tidak dikenali.",
                _elapsed(start),
            ),
            None,
        )

    if status is None:
        return (
            _na(
                "Pemeriksaan soundness tidak menentukan status Sound/Not Sound.",
                _elapsed(start),
            ),
            diagnostics,
        )

    try:
        value = bool(status)
    except Exception:
        return (
            _na(
                "Status soundness tidak dapat dibaca.",
                _elapsed(start),
            ),
            diagnostics,
        )
    return (
        MetricValue(
            value=value,
            status="ok",
            reason=None,
            seconds=_elapsed(start),
        ),
        diagnostics,
    )


def _evaluate_fitness(
    prepared: PreparedLog | None,
    model: ModelResult | None,
) -> MetricValue:
    start = time.perf_counter()
    unavailable = _log_metric_unavailable(prepared, model)
    if unavailable is not None:
        return _na(unavailable)

    try:
        raw = pm4py.fitness_token_based_replay(
            prepared.log, model.net, model.im, model.fm
        )
    except Exception as exc:
        return _na(_exception_reason("fitness", exc), _elapsed(start))

    if not isinstance(raw, dict):
        return _na(
            "Keluaran fitness tidak berbentuk kamus yang diharapkan.",
            _elapsed(start),
        )
    if "log_fitness" not in raw:
        return _na(
            "Keluaran fitness tidak memuat nilai 'log_fitness'.",
            _elapsed(start),
        )
    return _metric_from_number(raw["log_fitness"], "fitness", start)


def _evaluate_precision(
    prepared: PreparedLog | None,
    model: ModelResult | None,
) -> MetricValue:
    start = time.perf_counter()
    unavailable = _log_metric_unavailable(prepared, model)
    if unavailable is not None:
        return _na(unavailable)

    try:
        raw = pm4py.precision_token_based_replay(
            prepared.log, model.net, model.im, model.fm
        )
    except Exception as exc:
        return _na(_exception_reason("precision", exc), _elapsed(start))
    return _metric_from_number(raw, "precision", start)


def _evaluate_generalization(
    prepared: PreparedLog | None,
    model: ModelResult | None,
) -> MetricValue:
    start = time.perf_counter()
    unavailable = _log_metric_unavailable(prepared, model)
    if unavailable is not None:
        return _na(unavailable)

    try:
        raw = pm4py.generalization_tbr(
            prepared.log, model.net, model.im, model.fm
        )
    except Exception as exc:
        return _na(_exception_reason("generalization", exc), _elapsed(start))
    return _metric_from_number(raw, "generalization", start)


def _evaluate_simplicity(
    model: ModelResult | None,
) -> MetricValue:
    start = time.perf_counter()
    missing = _missing_model_reason(model)
    if missing is not None:
        return _na(missing)

    try:
        raw = pm4py.simplicity_petri_net(model.net, model.im, model.fm)
    except Exception as exc:
        return _na(_exception_reason("simplicity", exc), _elapsed(start))
    return _metric_from_number(raw, "simplicity", start)


def evaluate_quality(
    prepared: PreparedLog,
    model: ModelResult,
) -> QualityReport:
    """Evaluate soundness and the four PM4Py quality dimensions.

    ``prepared.log`` must be a PM4Py ``EventLog``. Metrics are wrapped
    individually, so an exception, missing key, NaN/inf value, or empty log
    only makes that metric ``N/A`` with a human-readable reason.
    """
    soundness, diagnostics = _evaluate_soundness(model)
    fitness = _evaluate_fitness(prepared, model)
    precision = _evaluate_precision(prepared, model)
    generalization = _evaluate_generalization(prepared, model)
    simplicity = _evaluate_simplicity(model)
    return QualityReport(
        soundness=soundness,
        fitness=fitness,
        precision=precision,
        generalization=generalization,
        simplicity=simplicity,
        diagnostics=diagnostics,
    )
