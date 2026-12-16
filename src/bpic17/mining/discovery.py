"""Discovery Petri net dengan Alpha Miner, Heuristics Miner, dan Inductive Miner PM4Py.

Ketiga fungsi menerima ``PreparedLog`` yang sama sehingga log dan
preprocessing dijamin identik. Waktu discovery diukur hanya di sekitar
pemanggilan algoritma PM4Py, tanpa impor, konversi log, atau render.
"""

from __future__ import annotations

import time
from collections.abc import Mapping
from typing import Any

import pm4py

from bpic17.models import ModelResult, PreparedLog


class DiscoveryError(RuntimeError):
    """Discovery gagal; pesan memuat algoritma dan penyebab aslinya."""


def _require_prepared(prepared: Any) -> PreparedLog:
    if not isinstance(prepared, PreparedLog):
        raise TypeError(
            "Discovery membutuhkan PreparedLog dari prepare_log, "
            f"bukan {type(prepared).__name__}."
        )
    if prepared.log is None:
        raise ValueError("PreparedLog.log tidak tersedia.")
    return prepared


def _elapsed(start: float) -> float:
    return time.perf_counter() - start


def _build_result(
    *,
    prepared: PreparedLog,
    algorithm: str,
    params: dict,
    net: Any,
    im: Any,
    fm: Any,
    discovery_seconds: float,
) -> ModelResult:
    return ModelResult(
        algorithm=algorithm,
        params=dict(params),
        net=net,
        im=im,
        fm=fm,
        n_cases=prepared.n_cases,
        n_events=prepared.n_events,
        discovery_seconds=discovery_seconds,
        pm4py_version=pm4py.__version__,
        data_signature=prepared.signature,
    )


def run_alpha(prepared: PreparedLog) -> ModelResult:
    """Jalankan Alpha Miner default PM4Py pada ``prepared.log``."""
    prepared = _require_prepared(prepared)
    start = time.perf_counter()
    try:
        net, im, fm = pm4py.discover_petri_net_alpha(prepared.log)
    except Exception as exc:
        raise DiscoveryError(
            f"Discovery alpha gagal: {type(exc).__name__}: {exc}"
        ) from exc
    seconds = _elapsed(start)

    return _build_result(
        prepared=prepared,
        algorithm="alpha",
        params={},
        net=net,
        im=im,
        fm=fm,
        discovery_seconds=seconds,
    )


def _validate_threshold(name: str, value: float) -> float:
    try:
        parsed = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} harus berupa angka 0.0-1.0.") from exc
    if not 0.0 <= parsed <= 1.0:
        raise ValueError(
            f"{name} harus berada pada rentang 0.0 sampai 1.0, bukan {parsed}."
        )
    return parsed


def run_heuristics(
    prepared: PreparedLog,
    dependency_threshold: float = 0.5,
    and_threshold: float = 0.65,
    loop_two_threshold: float = 0.5,
) -> ModelResult:
    """Jalankan Heuristics Miner PM4Py dengan parameter bawaan PM4Py."""
    prepared = _require_prepared(prepared)
    dep_th = _validate_threshold("dependency_threshold", dependency_threshold)
    and_th = _validate_threshold("and_threshold", and_threshold)
    loop_th = _validate_threshold("loop_two_threshold", loop_two_threshold)

    start = time.perf_counter()
    try:
        net, im, fm = pm4py.discover_petri_net_heuristics(
            prepared.log,
            dependency_threshold=dep_th,
            and_threshold=and_th,
            loop_two_threshold=loop_th,
        )
    except Exception as exc:
        raise DiscoveryError(
            f"Discovery heuristics gagal: {type(exc).__name__}: {exc}"
        ) from exc
    seconds = _elapsed(start)

    return _build_result(
        prepared=prepared,
        algorithm="heuristics",
        params={
            "dependency_threshold": dep_th,
            "and_threshold": and_th,
            "loop_two_threshold": loop_th,
        },
        net=net,
        im=im,
        fm=fm,
        discovery_seconds=seconds,
    )


def run_inductive(
    prepared: PreparedLog,
    noise_threshold: float = 0.0,
) -> ModelResult:
    """Jalankan Inductive Miner PM4Py dengan ``noise_threshold`` bawaan 0.0."""
    prepared = _require_prepared(prepared)
    threshold = _validate_threshold("noise_threshold", noise_threshold)

    start = time.perf_counter()
    try:
        net, im, fm = pm4py.discover_petri_net_inductive(
            prepared.log,
            noise_threshold=threshold,
        )
    except Exception as exc:
        raise DiscoveryError(
            f"Discovery inductive gagal: {type(exc).__name__}: {exc}"
        ) from exc
    seconds = _elapsed(start)

    return _build_result(
        prepared=prepared,
        algorithm="inductive",
        params={"noise_threshold": threshold},
        net=net,
        im=im,
        fm=fm,
        discovery_seconds=seconds,
    )


def model_structure_counts(model: ModelResult) -> dict[str, int]:
    """Jumlah place, transition (visible & silent), dan arc untuk ditampilkan di UI."""
    net = model.net
    transitions = getattr(net, "transitions", ()) or ()
    silent = sum(1 for t in transitions if getattr(t, "label", None) is None)
    visible = len(transitions) - silent
    return {
        "places": len(net.places),
        "transitions": len(transitions),
        "visible_transitions": visible,
        "silent_transitions": silent,
        "arcs": len(net.arcs),
    }


def _place_label(place: Any) -> str:
    name = getattr(place, "name", None)
    if name is None:
        return str(place)
    return str(name)


def format_marking(marking: Mapping | None) -> str:
    """Marking sebagai teks terurut, mis. ``"start=1, end=0"``."""
    if not marking:
        return "kosong"
    items = sorted(
        ((_place_label(place), int(tokens)) for place, tokens in marking.items()),
        key=lambda item: item[0],
    )
    return ", ".join(f"{name}={tokens}" for name, tokens in items)


__all__ = [
    "DiscoveryError",
    "format_marking",
    "model_structure_counts",
    "run_alpha",
    "run_heuristics",
    "run_inductive",
]
