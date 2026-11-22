"""Validasi 11.7 A, B, C pada dataset BPIC17 asli (Anggota 2).

Test ini tidak memuat angka acuan. Semua ekspektasi dihitung dari dataset yang
sedang dibaca, lalu hasil ``run_abc`` dibandingkan dengan:

1. konsistensi internal antar-butir (A, B, C dan ``filter_contains``);
2. API durasi PM4Py (``get_all_case_durations``) sebagai sumber independen.

Perbandingan terhadap angka acuan PRD hanya dilakukan di dokumentasi.
Dataset BPIC17 tidak di-commit; test dilewati bila file tidak tersedia.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from bpic17 import config
from bpic17.analysis.ex_11_7_abc import run_abc
from bpic17.core.filters_contains import filter_contains
from bpic17.core.filters_endpoint import filter_endpoint

REPO = Path(__file__).resolve().parents[1]
DATASET_CANDIDATES = [
    REPO / "datasets" / "BPI Challenge 2017.xes.gz",
    REPO / "data" / "BPI Challenge 2017.xes",
    REPO / "data" / "BPI Challenge 2017.xes.gz",
    REPO / "data" / "BPIC17.xes",
]

pytestmark = pytest.mark.slow


def _dataset_path() -> Path:
    for candidate in DATASET_CANDIDATES:
        if candidate.exists():
            return candidate
    pytest.skip(
        "Dataset BPIC17 tidak tersedia; letakkan di "
        + " atau ".join(str(path) for path in DATASET_CANDIDATES)
    )


@pytest.fixture(scope="module")
def real_log() -> pd.DataFrame:
    """Baca dataset sekali untuk seluruh test modul, dengan kontrak A1."""
    pytest.importorskip("pm4py")

    from scripts.analyze_a2_ex117_abc import _load_dataset

    df, _loader, _order_added = _load_dataset(_dataset_path())
    return df


@pytest.fixture(scope="module")
def abc_results(real_log: pd.DataFrame) -> list:
    """Hasilkan A/B/C memakai helper durasi A1 yang sebenarnya."""
    return run_abc(real_log)


def test_dataset_has_required_columns_without_invalid_timestamps(real_log):
    for column in config.REQUIRED_COLUMNS:
        assert column in real_log.columns
        assert real_log[column].notna().all()
    assert real_log[config.TIMESTAMP].notna().all()


def test_a_counts_every_unique_case_once(real_log, abc_results):
    result_a = abc_results[0]

    assert result_a.code == "11.7-A"
    assert result_a.n_cases == real_log[config.CASE_ID].nunique()
    assert result_a.denominator == result_a.n_cases
    assert len(result_a.case_ids) == len(set(result_a.case_ids))
    assert set(result_a.case_ids) == set(real_log[config.CASE_ID].unique())


def test_b_matches_independent_pm4py_durations(real_log, abc_results):
    """Mean 11.7 B harus sama dengan hitungan durasi milik PM4Py sendiri."""
    pm4py = pytest.importorskip("pm4py")

    result_b = abc_results[1]
    durations_seconds = pm4py.get_all_case_durations(
        pm4py.convert_to_event_log(real_log),
        business_hours=False,
    )
    expected = sum(durations_seconds) / len(durations_seconds) / 86400.0

    assert result_b.n_cases == real_log[config.CASE_ID].nunique()
    assert result_b.mean_cycle_days == pytest.approx(expected, rel=1e-9)


def test_c_matches_filter_contains_and_uses_full_trace(real_log, abc_results):
    result_c = abc_results[2]

    expected_ids = filter_contains(real_log, config.ACT_O_ACCEPTED)
    assert result_c.n_cases == len(expected_ids)
    assert result_c.case_ids == expected_ids
    assert result_c.denominator == real_log[config.CASE_ID].nunique()
    assert result_c.percentage == pytest.approx(
        len(expected_ids) / real_log[config.CASE_ID].nunique() * 100.0
    )

    accepted = real_log[
        real_log[config.CASE_ID].isin(expected_ids)
    ]
    span_days = (
        accepted.groupby(config.CASE_ID)[config.TIMESTAMP].max()
        - accepted.groupby(config.CASE_ID)[config.TIMESTAMP].min()
    ).dt.total_seconds() / 86400.0
    assert result_c.mean_cycle_days == pytest.approx(span_days.mean(), rel=1e-9)


def test_c_evidence_covers_every_selected_case(real_log, abc_results):
    evidence = abc_results[2].evidence
    expected_ids = filter_contains(real_log, config.ACT_O_ACCEPTED)

    assert list(evidence.columns) == config.EVIDENCE_COLUMNS
    assert set(evidence["case_id"]) == set(expected_ids)
    assert (evidence["activity"] == config.ACT_O_ACCEPTED).all()
    assert (evidence["role"] == "trigger").all()

    trigger_events = real_log[config.ACTIVITY] == config.ACT_O_ACCEPTED
    assert len(evidence) == int(trigger_events.sum())

    positions = real_log.assign(
        _pos=real_log.groupby(config.CASE_ID, sort=False).cumcount()
    )
    expected_positions = positions.loc[trigger_events, "_pos"].tolist()
    assert evidence["position"].tolist() == expected_positions


def test_run_11_7_integrates_actual_run_de(real_log, abc_results):
    """Penggabung A2 harus memakai hasil D/E A3 yang sebenarnya."""
    from bpic17.analysis.ex_11_7 import run_11_7

    combined = run_11_7(real_log)

    assert [result.code for result in combined] == [
        "11.7-A",
        "11.7-B",
        "11.7-C",
        "11.7-D",
        "11.7-E",
    ]
    assert [result.n_cases for result in combined[:3]] == [
        result.n_cases for result in abc_results
    ]
    assert combined[3].case_ids == filter_contains(
        real_log, config.ACT_O_REFUSED
    )
    assert combined[4].case_ids == filter_endpoint(
        real_log, config.ACT_O_CANCELLED
    )
    assert combined[3].denominator == real_log[config.CASE_ID].nunique()
    assert combined[4].denominator == real_log[config.CASE_ID].nunique()
