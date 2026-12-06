"""Soundness and quality evaluation backed by PM4Py.

This module is intentionally GUI-free so it can run inside the existing
``AnalysisWorker`` thread. Every metric is evaluated independently: one
failure must never erase the others or be reported as a misleading zero.
"""

from __future__ import annotations

import math
import multiprocessing
import queue as queue_mod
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
_ORIGINAL_CHECK_SOUNDNESS = pm4py.check_soundness
_SUBPROCESS_MIN_ARCS = 40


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


def _soundness_subprocess_entry(
    net: Any,
    im: Any,
    fm: Any,
    out_queue: Any,
) -> None:
    """Top-level worker for spawned soundness check (avoids GIL contention)."""
    start = time.perf_counter()
    try:
        raw = pm4py.check_soundness(net, im, fm)
    except Exception as exc:
        out_queue.put((_na(_exception_reason("soundness", exc), _elapsed(start)), None))
        return
    out_queue.put(_parse_soundness_result(raw, start))


def _parse_soundness_result(
    raw: Any,
    start: float,
) -> tuple[MetricValue, dict | None]:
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

    return _parse_soundness_result(raw, start)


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
    *,
    include_soundness: bool = True,
    include_precision: bool = True,
    soundness_timeout: float | None = None,
) -> QualityReport:
    """Evaluate soundness and the four PM4Py quality dimensions.

    ``prepared.log`` must be a PM4Py ``EventLog``. Metrics are wrapped
    individually, so an exception, missing key, NaN/inf value, or empty log
    only makes that metric ``N/A`` with a human-readable reason.

    When ``soundness_timeout`` is set, soundness runs in a separate spawned
    process in parallel with the log-based metrics (avoiding Python GIL
    contention) and is terminated cleanly if it exceeds the timeout.
    """
    overall_start = time.perf_counter()

    simplicity = _evaluate_simplicity(model)
    fitness = _evaluate_fitness(prepared, model)
    generalization = _evaluate_generalization(prepared, model)
    precision = (
        _evaluate_precision(prepared, model)
        if include_precision
        else _na("Pemeriksaan precision dilewati oleh pengguna.")
    )

    if not include_soundness:
        soundness = _na("Pemeriksaan soundness dilewati oleh pengguna.")
        diagnostics = None
    elif (
        soundness_timeout is not None
        and _missing_model_reason(model) is None
        and pm4py.check_soundness is _ORIGINAL_CHECK_SOUNDNESS
        and len(model.net.arcs) >= _SUBPROCESS_MIN_ARCS
    ):
        soundness_start = time.perf_counter()
        ctx = multiprocessing.get_context("spawn")
        soundness_queue = ctx.Queue(maxsize=1)
        soundness_proc = ctx.Process(
            target=_soundness_subprocess_entry,
            args=(model.net, model.im, model.fm, soundness_queue),
            daemon=True,
        )
        soundness_proc.start()
        soundness_proc.join(timeout=soundness_timeout)
        if soundness_proc.is_alive():
            soundness_proc.terminate()
            soundness_proc.join(timeout=1.0)
            soundness = _na(
                f"Pemeriksaan soundness melebihi batas waktu "
                f"({soundness_timeout:.0f} detik) karena model terlalu kompleks.",
                _elapsed(soundness_start),
            )
            diagnostics = None
        else:
            try:
                soundness, diagnostics = soundness_queue.get_nowait()
            except queue_mod.Empty:
                soundness = _na(
                    "Proses pemeriksaan soundness berhenti tanpa hasil.",
                    _elapsed(soundness_start),
                )
                diagnostics = None
        soundness_queue.close()
        soundness_queue.join_thread()
    else:
        soundness, diagnostics = _evaluate_soundness(model)

    return QualityReport(
        soundness=soundness,
        fitness=fitness,
        precision=precision,
        generalization=generalization,
        simplicity=simplicity,
        diagnostics=diagnostics,
    )
