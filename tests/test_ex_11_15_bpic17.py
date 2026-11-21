"""Validasi 11.15 pada BPIC17 asli dengan pembanding export Disco.

Angka acuan complete-only (13 case) berasal dari PRD dan materi Celonis. Export
Disco ``exports/filter_ex1115.csv`` hanya memuat 12 case, sehingga export
dipakai sebagai pembanding informatif: ID-nya harus menjadi subset hasil XES,
sedangkan ``Application_900460993`` dicatat sebagai celah export yang diketahui.
Test dilewati bila dataset XES atau export Disco tidak tersedia.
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
DISCO_EXPORT = REPO / "exports" / "filter_ex1115.csv"
REFERENCE_COMPLETE_ONLY_CASES = 13
KNOWN_EXPORT_GAP = {"Application_900460993"}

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


@pytest.fixture(scope="module")
def disco_reference() -> dict:
    """Case dan event acuan yang diturunkan dari export event Disco."""
    if not DISCO_EXPORT.exists():
        pytest.skip(
            f"Export Disco tidak tersedia: {DISCO_EXPORT}. Jalankan filter "
            "11.15 di Disco lalu ekspor event-nya."
        )

    df = pd.read_csv(DISCO_EXPORT, encoding="utf-8-sig")
    activity = (
        df["Activity"].astype("string").str.strip().str.casefold()
    )
    target = df.loc[activity.eq(config.ACT_W_FRAUD.casefold())]
    counts = target.groupby("Case ID").size()

    return {
        "counts": counts,
        "case_ids": counts.loc[counts >= 2].index.tolist(),
        "n_cases": int((counts >= 2).sum()),
        "n_activity_events": int(len(target)),
        "lifecycles": sorted(
            df["lifecycle:transition"].dropna().unique().tolist()
        ),
    }


def test_11_15_matches_reference_case_count(result, disco_reference):
    print(
        f"\n11.15 complete-only: {result.n_cases} case "
        f"(denominator {result.denominator})"
    )
    print(f"Acuan complete-only: {REFERENCE_COMPLETE_ONLY_CASES} case")
    print(
        f"Disco reference    : {disco_reference['n_cases']} case, "
        f"{disco_reference['n_activity_events']} event aktivitas, "
        f"lifecycle={disco_reference['lifecycles']}"
    )
    print(
        f"Event complete di aplikasi: {result.details['n_complete_events']}"
    )

    assert result.n_cases == REFERENCE_COMPLETE_ONLY_CASES


def test_11_15_disco_ids_subset_of_result(result, disco_reference):
    expected = set(disco_reference["case_ids"])
    actual = set(result.case_ids)
    missing = sorted(expected - actual)
    extra = sorted(actual - expected)

    print(f"\nID hanya di Disco : {missing or 'tidak ada'}")
    print(f"ID hanya di aplikasi: {extra or 'tidak ada'}")
    print(f"ID aplikasi ({len(actual)}): {sorted(actual)}")

    assert not missing, f"ID Disco tidak ditemukan di hasil: {missing}"
    assert set(extra) <= KNOWN_EXPORT_GAP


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
