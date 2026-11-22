"""Validasi 11.15 pada BPIC17 asli.

Angka acuan complete-only (13 case) berasal dari PRD dan materi Celonis. Test
dilewati bila dataset XES tidak tersedia.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from bpic17 import config
from bpic17.analysis import ex_11_15
from bpic17.analysis.ex_11_15 import run_11_15

REPO = Path(__file__).resolve().parents[1]
DATASET_CANDIDATES = [
    REPO / "datasets" / "BPI Challenge 2017.xes.gz",
    REPO / "data" / "BPI Challenge 2017.xes",
    REPO / "data" / "BPIC17.xes",
]
REFERENCE_COMPLETE_ONLY_CASES = 13

pytestmark = pytest.mark.slow


def _dataset_path() -> Path:
    for candidate in DATASET_CANDIDATES:
        if candidate.exists():
            return candidate
    pytest.skip(
        "Dataset BPIC17 tidak tersedia; letakkan di "
        + " atau ".join(str(path) for path in DATASET_CANDIDATES)
    )


def _reference_mean_cycle_days(
    df: pd.DataFrame,
    case_ids: list[str] | None = None,
) -> float | None:
    """Test double selama ``mean_cycle_days`` milik A1 masih stub."""
    if df.empty:
        return None
    if case_ids is None:
        case_ids = df[config.CASE_ID].dropna().unique().tolist()
    elif len(case_ids) == 0:
        return None

    selected = df[df[config.CASE_ID].isin(case_ids)]
    if selected.empty:
        return None

    grouped = selected.groupby(config.CASE_ID)[config.TIMESTAMP].agg(
        ["min", "max"]
    )
    durations = (
        grouped["max"] - grouped["min"]
    ).dt.total_seconds() / 86400.0
    return float(durations.mean())


@pytest.fixture(scope="module")
def real_log() -> pd.DataFrame:
    """Baca XES sekali untuk seluruh modul dengan kontrak A1."""
    pm4py = pytest.importorskip("pm4py")

    from scripts.analyze_a2_ex117_abc import _normalize_contract

    log = pm4py.read_xes(str(_dataset_path()))
    df = (
        log.copy()
        if isinstance(log, pd.DataFrame)
        else pm4py.convert_to_dataframe(log)
    )
    normalized, _ = _normalize_contract(df)
    return normalized


@pytest.fixture(scope="module")
def result(real_log: pd.DataFrame, request) -> object:
    """Jalankan 11.15 pada log asli; ganti durasi hanya bila A1 masih stub."""
    try:
        ex_11_15.mean_cycle_days(real_log, [])
    except NotImplementedError:
        previous = ex_11_15.mean_cycle_days
        ex_11_15.mean_cycle_days = _reference_mean_cycle_days
        request.addfinalizer(
            lambda: setattr(ex_11_15, "mean_cycle_days", previous)
        )
    return run_11_15(real_log)


def test_11_15_matches_reference_case_count(result):
    print(
        f"\n11.15 complete-only: {result.n_cases} case "
        f"(denominator {result.denominator})"
    )
    print(f"Acuan complete-only: {REFERENCE_COMPLETE_ONLY_CASES} case")
    print(
        f"Event complete di aplikasi: {result.details['n_complete_events']}"
    )

    assert result.n_cases == REFERENCE_COMPLETE_ONLY_CASES


def test_11_15_denominator_is_total_cases(real_log, result):
    assert result.denominator == real_log[config.CASE_ID].nunique()


def test_11_15_evidence_only_complete_events(result):
    if "lifecycle" not in result.evidence.columns:
        pytest.skip("Log tidak memiliki kolom lifecycle")

    lifecycles = (
        result.evidence["lifecycle"].astype("string").str.strip().str.casefold()
    )
    assert set(lifecycles.dropna().unique()) == {"complete"}
    assert (result.evidence["role"] == "complete").all()
