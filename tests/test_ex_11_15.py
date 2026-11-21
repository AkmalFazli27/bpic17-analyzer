from __future__ import annotations

import pandas as pd
import pytest

from bpic17 import config
from bpic17.analysis import ex_11_15
from bpic17.analysis.ex_11_15 import run_11_15
from tests.helpers import make_log

ACTIVITY = "W_Assess Potential Fraud"


def _event(
    case: str,
    lifecycle: str = "complete",
    timestamp: str = "2020-01-01 00:00:00",
    activity: str = ACTIVITY,
    resource: str | None = "R1",
) -> dict:
    return {
        "case": case,
        "activity": activity,
        "timestamp": timestamp,
        "lifecycle": lifecycle,
        "resource": resource,
    }


def _reference_mean_cycle_days(
    df: pd.DataFrame,
    case_ids: list[str] | None = None,
) -> float | None:
    """Test double untuk helper durasi milik A1 yang masih stub."""
    if df.empty or case_ids == []:
        return None
    return 2.5


@pytest.fixture(autouse=True)
def use_reference_durations(monkeypatch):
    monkeypatch.setattr(
        ex_11_15,
        "mean_cycle_days",
        _reference_mean_cycle_days,
    )


def test_scheduled_twice_complete_once_fails():
    df = make_log(
        [
            _event("C1", "schedule", "2020-01-01 00:00:00"),
            _event("C1", "schedule", "2020-01-02 00:00:00"),
            _event("C1", "complete", "2020-01-03 00:00:00"),
        ]
    )

    result = run_11_15(df)

    assert result.n_cases == 0
    assert result.case_ids == []
    assert result.details["complete_counts"]["C1"] == 1
    assert len(result.evidence) == 0


def test_complete_twice_passes():
    df = make_log(
        [
            _event("C1", "complete", "2020-01-01 00:00:00"),
            _event("C1", "complete", "2020-01-02 00:00:00"),
        ]
    )

    result = run_11_15(df)

    assert result.n_cases == 1
    assert result.denominator == 1
    assert result.percentage == 100.0
    assert result.case_ids == ["C1"]
    assert result.details["complete_counts"]["C1"] == 2
    assert result.mean_cycle_days == 2.5

    assert list(result.evidence.columns) == config.EVIDENCE_COLUMNS
    assert len(result.evidence) == 2
    assert set(result.evidence["case_id"]) == {"C1"}
    assert (result.evidence["role"] == "complete").all()
    assert result.evidence["position"].tolist() == [0, 1]


def test_complete_and_abort_fails():
    df = make_log(
        [
            _event("C1", "complete", "2020-01-01 00:00:00"),
            _event("C1", "ate_abort", "2020-01-02 00:00:00"),
        ]
    )

    result = run_11_15(df)

    assert result.n_cases == 0
    assert result.details["complete_counts"]["C1"] == 1


def test_three_complete_passes():
    df = make_log(
        [
            _event("C1", "complete", "2020-01-01 00:00:00"),
            _event("C1", "complete", "2020-01-02 00:00:00"),
            _event("C1", "complete", "2020-01-03 00:00:00"),
        ]
    )

    result = run_11_15(df)

    assert result.n_cases == 1
    assert result.details["complete_counts"]["C1"] == 3
    assert len(result.evidence) == 3


def test_case_counted_once():
    df = make_log(
        [
            _event("C1", "complete", "2020-01-01 00:00:00"),
            _event("C1", "complete", "2020-01-02 00:00:00"),
            _event("C1", "complete", "2020-01-03 00:00:00"),
            _event("C1", "complete", "2020-01-04 00:00:00"),
            _event("C2", "complete", "2020-01-01 00:00:00"),
            _event("C2", "complete", "2020-01-02 00:00:00"),
        ]
    )

    result = run_11_15(df)

    assert result.n_cases == 2
    assert result.case_ids.count("C1") == 1
    assert result.case_ids.count("C2") == 1
    assert len(result.case_ids) == len(set(result.case_ids))


def test_case_without_activity_does_not_appear():
    df = make_log(
        [
            _event("C1", "complete", "2020-01-01 00:00:00"),
            _event("C1", "complete", "2020-01-02 00:00:00"),
            _event(
                "C2",
                "complete",
                "2020-01-01 00:00:00",
                activity="A_Create Application",
            ),
        ]
    )

    result = run_11_15(df)

    assert result.case_ids == ["C1"]
    assert "C2" not in result.details["complete_counts"]
    assert set(result.evidence["case_id"]) == {"C1"}
    assert result.denominator == 2


def test_activity_name_case_insensitive():
    df = make_log(
        [
            _event("C1", "complete", "2020-01-01 00:00:00", "W_Assess potential fraud"),
            _event("C1", "complete", "2020-01-02 00:00:00", "W_Assess potential fraud"),
        ]
    )

    result = run_11_15(df)

    assert result.n_cases == 1
    assert result.case_ids == ["C1"]


def test_missing_lifecycle_warns_and_treats_all_as_complete():
    df = make_log(
        [
            _event("C1", "complete", "2020-01-01 00:00:00"),
            _event("C1", "schedule", "2020-01-02 00:00:00"),
        ]
    ).drop(columns=[config.LIFECYCLE])

    with pytest.warns(UserWarning, match="lifecycle:transition"):
        result = run_11_15(df)

    assert result.n_cases == 1
    assert result.details["complete_counts"]["C1"] == 2
    assert result.details["all_status_n_cases"] == 1
    assert any("PERINGATAN" in note for note in result.notes)


def test_notes_compare_complete_only_with_all_status():
    df = make_log(
        [
            _event("C1", "complete", "2020-01-01 00:00:00"),
            _event("C1", "schedule", "2020-01-02 00:00:00"),
            _event("C2", "complete", "2020-01-01 00:00:00"),
            _event("C2", "complete", "2020-01-02 00:00:00"),
        ]
    )

    result = run_11_15(df)
    notes = " ".join(result.notes)

    assert result.n_cases == 1
    assert result.details["all_status_n_cases"] == 2
    assert "complete-only 1 case" in notes
    assert "semua status dengan aturan >= 2 2 case" in notes
    assert "selisih 1 case" in notes


def test_empty_log_returns_empty_result():
    result = run_11_15(make_log([]))

    assert result.n_cases == 0
    assert result.denominator == 0
    assert result.percentage is None
    assert result.mean_cycle_days is None
    assert result.case_ids == []
    assert list(result.evidence.columns) == config.EVIDENCE_COLUMNS
