from __future__ import annotations

import pandas as pd

from bpic17 import config
from bpic17.explorer.case_detail import (
    case_memberships,
    get_case_events,
    search_cases,
)
from bpic17.models import AnalysisResult
from tests.helpers import make_log


def _make_result(code: str, case_ids: list[str]) -> AnalysisResult:
    return AnalysisResult(
        code=code,
        title=code,
        rule="rule",
        n_cases=len(case_ids),
        denominator=len(case_ids),
        percentage=100.0 if case_ids else None,
        mean_cycle_days=None,
        case_ids=case_ids,
    )


# ---------------------------------------------------------------------------
# Case Explorer
# ---------------------------------------------------------------------------


def test_get_case_events_sorted():
    df = make_log(
        [
            {
                "case": "C1",
                "activity": "B",
                "timestamp": "2020-01-02 00:00:00",
            },
            {
                "case": "C1",
                "activity": "A",
                "timestamp": "2020-01-01 00:00:00",
            },
        ]
    )

    events = get_case_events(df, "C1")

    assert list(events["activity"]) == ["A", "B"]
    assert list(events.columns) == config.EVIDENCE_COLUMNS
    assert events["position"].tolist() == [0, 1]
    assert (events["role"] == "event").all()


def test_get_case_events_uses_order_for_equal_timestamps():
    df = make_log(
        [
            {
                "case": "C1",
                "activity": "B",
                "timestamp": "2020-01-01 00:00:00",
            },
            {
                "case": "C1",
                "activity": "A",
                "timestamp": "2020-01-01 00:00:00",
            },
        ]
    )

    events = get_case_events(df, "C1")

    assert list(events["activity"]) == ["B", "A"]


def test_get_case_events_missing_case_returns_empty():
    df = make_log(
        [
            {
                "case": "C1",
                "activity": "A",
                "timestamp": "2020-01-01 00:00:00",
            }
        ]
    )

    events = get_case_events(df, "C2")

    assert events.empty
    assert list(events.columns) == config.EVIDENCE_COLUMNS


def test_get_case_events_handles_missing_optional_columns():
    df = make_log(
        [
            {
                "case": "C1",
                "activity": "A",
                "timestamp": "2020-01-01 00:00:00",
            }
        ]
    ).drop(columns=[config.LIFECYCLE, config.RESOURCE])

    events = get_case_events(df, "C1")

    assert list(events.columns) == config.EVIDENCE_COLUMNS
    assert events["lifecycle"].isna().all()
    assert events["resource"].isna().all()


def test_get_case_events_does_not_modify_input():
    df = make_log(
        [
            {
                "case": "C1",
                "activity": "A",
                "timestamp": "2020-01-01 00:00:00",
            }
        ]
    )
    before = df.copy(deep=True)

    get_case_events(df, "C1")

    pd.testing.assert_frame_equal(df, before)


def test_search_cases_case_insensitive():
    assert search_cases(["Case-1", "OTHER"], "case") == ["Case-1"]


def test_search_cases_empty_query_returns_all():
    case_ids = ["Case-1", "Case-2"]

    assert search_cases(case_ids, "  ") == case_ids


def test_search_cases_no_match_returns_empty():
    assert search_cases(["Case-1"], "xyz") == []


def test_case_memberships_returns_codes():
    result = _make_result("11.7-C", ["C1"])

    assert case_memberships(make_log([]), "C1", [result]) == ["11.7-C"]


def test_case_memberships_multiple_results_preserve_order():
    results = [
        _make_result("11.7-C", ["C1"]),
        _make_result("11.22", ["C2"]),
        _make_result("11.7-D", ["C1"]),
    ]

    assert case_memberships(make_log([]), "C1", results) == [
        "11.7-C",
        "11.7-D",
    ]


def test_case_memberships_missing_case_returns_empty():
    result = _make_result("11.7-C", ["C1"])

    assert case_memberships(make_log([]), "C2", [result]) == []
