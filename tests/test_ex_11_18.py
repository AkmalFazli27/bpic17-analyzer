from __future__ import annotations

import pytest

from bpic17 import config
from bpic17.analysis.ex_11_18 import run_11_18
from tests.helpers import make_log

ACTIVITY = config.ACT_W_FRAUD


def _event(
    case: str,
    *,
    activity: str = ACTIVITY,
    timestamp: str = "2020-01-01 00:00:00",
    lifecycle: str = config.LIFECYCLE_COMPLETE,
    resource: object = "R1",
) -> dict:
    return {
        "case": case,
        "activity": activity,
        "timestamp": timestamp,
        "lifecycle": lifecycle,
        "resource": resource,
    }


def test_same_resource_complete_passes(fraud_same_resource_log):
    result = run_11_18(fraud_same_resource_log)

    assert result.code == "11.18"
    assert result.n_cases == 1
    assert result.case_ids == ["C1"]
    assert result.denominator == 1
    assert result.percentage == 100.0
    assert result.details["resource_counts"]["C1"]["R1"] == 2
    assert result.mean_cycle_days == pytest.approx(1.0)


def test_different_resource_complete_fails(fraud_diff_resource_log):
    result = run_11_18(fraud_diff_resource_log)

    assert result.n_cases == 0
    assert result.case_ids == []
    assert result.denominator == 1
    assert result.percentage == 0.0
    assert result.details["resource_counts"]["C1"] == {"R1": 1, "R2": 1}


def test_empty_and_whitespace_resource_not_same(fraud_empty_resource_log):
    result = run_11_18(fraud_empty_resource_log)

    assert result.n_cases == 0
    assert result.case_ids == []
    assert result.denominator == 1
    notes = " ".join(result.notes).casefold()
    assert "resource" in notes
    assert "kosong" in notes or "dikecualikan" in notes


def test_none_resource_not_same():
    df = make_log(
        [
            _event("C1", timestamp="2020-01-01 00:00:00", resource=None),
            _event("C1", timestamp="2020-01-02 00:00:00", resource=None),
        ]
    )

    result = run_11_18(df)

    assert result.n_cases == 0
    assert result.case_ids == []
    assert result.denominator == 1


def test_nan_resource_not_same():
    df = make_log(
        [
            _event("C1", timestamp="2020-01-01 00:00:00", resource=float("nan")),
            _event("C1", timestamp="2020-01-02 00:00:00", resource=float("nan")),
        ]
    )

    result = run_11_18(df)

    assert result.n_cases == 0
    assert result.case_ids == []
    assert result.denominator == 1


def test_valid_resource_plus_blank_resource_not_same():
    df = make_log(
        [
            _event("C1", timestamp="2020-01-01 00:00:00", resource="R1"),
            _event("C1", timestamp="2020-01-02 00:00:00", resource="   "),
        ]
    )

    result = run_11_18(df)

    assert result.n_cases == 0
    assert result.case_ids == []
    assert result.denominator == 1


def test_non_complete_lifecycle_ignored():
    df = make_log(
        [
            _event("C1", timestamp="2020-01-01 00:00:00", lifecycle="complete"),
            _event("C1", timestamp="2020-01-02 00:00:00", lifecycle="schedule"),
            _event("C1", timestamp="2020-01-03 00:00:00", lifecycle="start"),
            _event("C2", timestamp="2020-01-01 00:00:00", lifecycle="complete"),
            _event("C2", timestamp="2020-01-02 00:00:00", lifecycle="complete"),
            _event("C2", timestamp="2020-01-03 00:00:00", lifecycle="schedule"),
        ]
    )

    result = run_11_18(df)

    assert result.n_cases == 1
    assert result.case_ids == ["C2"]
    assert result.details["resource_counts"]["C1"] == {"R1": 1}
    assert result.details["resource_counts"]["C2"] == {"R1": 2}


def test_three_occurrences_two_complete_same_resource_passes():
    df = make_log(
        [
            _event("C1", timestamp="2020-01-01 00:00:00", lifecycle="complete"),
            _event("C1", timestamp="2020-01-02 00:00:00", lifecycle="schedule"),
            _event("C1", timestamp="2020-01-03 00:00:00", lifecycle="complete"),
        ]
    )

    result = run_11_18(df)

    assert result.n_cases == 1
    assert result.case_ids == ["C1"]
    assert result.details["resource_counts"]["C1"]["R1"] == 2
    assert len(result.evidence) == 2


def test_case_counted_once_when_multiple_resources_qualify():
    df = make_log(
        [
            _event("C1", timestamp="2020-01-01 00:00:00", resource="R1"),
            _event("C1", timestamp="2020-01-02 00:00:00", resource="R1"),
            _event("C1", timestamp="2020-01-03 00:00:00", resource="R2"),
            _event("C1", timestamp="2020-01-04 00:00:00", resource="R2"),
        ]
    )

    result = run_11_18(df)

    assert result.n_cases == 1
    assert result.case_ids == ["C1"]
    assert result.denominator == 1
    assert result.percentage == 100.0
    assert result.details["resource_counts"]["C1"] == {"R1": 2, "R2": 2}


def test_denominator_counts_all_cases_in_active_log():
    df = make_log(
        [
            _event("C1", timestamp="2020-01-01 00:00:00", resource="R1"),
            _event("C1", timestamp="2020-01-02 00:00:00", resource="R1"),
            _event("C2", timestamp="2020-01-01 00:00:00", resource="R1"),
            _event("C2", timestamp="2020-01-02 00:00:00", resource="R2"),
            _event(
                "C3",
                activity="A_Create Application",
                timestamp="2020-01-01 00:00:00",
                resource="R1",
            ),
            _event("C4", timestamp="2020-01-01 00:00:00", lifecycle="schedule"),
            _event("C4", timestamp="2020-01-02 00:00:00", lifecycle="schedule"),
        ]
    )

    result = run_11_18(df)

    assert result.n_cases == 1
    assert result.case_ids == ["C1"]
    assert result.denominator == 4
    assert result.percentage == 25.0


def test_evidence_uses_contract_columns(fraud_same_resource_log):
    result = run_11_18(fraud_same_resource_log)

    assert list(result.evidence.columns) == config.EVIDENCE_COLUMNS
    assert len(result.evidence) == 2
    assert set(result.evidence["case_id"]) == {"C1"}
    assert set(result.evidence["activity"]) == {ACTIVITY}


def test_evidence_role_is_complete():
    df = make_log(
        [
            _event("C1", timestamp="2020-01-01 00:00:00", lifecycle="complete"),
            _event("C1", timestamp="2020-01-02 00:00:00", lifecycle="schedule"),
            _event("C1", timestamp="2020-01-03 00:00:00", lifecycle="complete"),
        ]
    )

    result = run_11_18(df)

    assert (result.evidence["role"] == "complete").all()
    lifecycles = (
        result.evidence["lifecycle"].astype("string").str.strip().str.casefold()
    )
    assert set(lifecycles.dropna().unique()) == {"complete"}


def test_evidence_position_uses_full_trace_positions():
    df = make_log(
        [
            _event(
                "C1",
                activity="A_Create Application",
                timestamp="2020-01-01 00:00:00",
            ),
            _event("C1", timestamp="2020-01-02 00:00:00"),
            _event(
                "C1",
                activity="A_Validating",
                timestamp="2020-01-03 00:00:00",
            ),
            _event("C1", timestamp="2020-01-04 00:00:00"),
        ]
    )

    result = run_11_18(df)

    assert result.n_cases == 1
    assert result.evidence["position"].tolist() == [1, 3]


def test_empty_log_returns_empty_result():
    result = run_11_18(make_log([]))

    assert result.n_cases == 0
    assert result.denominator == 0
    assert result.percentage is None
    assert result.mean_cycle_days is None
    assert result.case_ids == []
    assert list(result.evidence.columns) == config.EVIDENCE_COLUMNS
    assert result.evidence.empty


def test_missing_lifecycle_warns_and_treats_all_as_complete():
    df = make_log(
        [
            _event("C1", timestamp="2020-01-01 00:00:00", lifecycle="complete"),
            _event("C1", timestamp="2020-01-02 00:00:00", lifecycle="schedule"),
        ]
    ).drop(columns=[config.LIFECYCLE])

    with pytest.warns(UserWarning, match="lifecycle:transition"):
        result = run_11_18(df)

    assert result.n_cases == 1
    assert result.case_ids == ["C1"]
    assert result.details["resource_counts"]["C1"]["R1"] == 2
    assert any("lifecycle" in note.casefold() for note in result.notes)


def test_evidence_only_includes_qualifying_resource_events():
    df = make_log(
        [
            _event("C1", timestamp="2020-01-01 00:00:00", resource="R1"),
            _event("C1", timestamp="2020-01-02 00:00:00", resource="R1"),
            _event("C1", timestamp="2020-01-03 00:00:00", resource="R2"),
            _event("C1", timestamp="2020-01-04 00:00:00", resource="   "),
        ]
    )

    result = run_11_18(df)

    assert result.n_cases == 1
    assert result.details["resource_counts"]["C1"] == {"R1": 2, "R2": 1}
    assert len(result.evidence) == 2
    assert result.evidence["resource"].tolist() == ["R1", "R1"]
    assert result.evidence["position"].tolist() == [0, 1]


def test_evidence_includes_all_qualifying_resources():
    df = make_log(
        [
            _event("C1", timestamp="2020-01-01 00:00:00", resource="R1"),
            _event("C1", timestamp="2020-01-02 00:00:00", resource="R1"),
            _event("C1", timestamp="2020-01-03 00:00:00", resource="R2"),
            _event("C1", timestamp="2020-01-04 00:00:00", resource="R2"),
        ]
    )

    result = run_11_18(df)

    assert result.n_cases == 1
    assert result.details["resource_counts"]["C1"] == {"R1": 2, "R2": 2}
    assert len(result.evidence) == 4
    assert result.evidence["resource"].tolist() == ["R1", "R1", "R2", "R2"]
    assert result.evidence["position"].tolist() == [0, 1, 2, 3]
