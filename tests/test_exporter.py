from __future__ import annotations

import pandas as pd

from bpic17 import config
from bpic17.core.loader import load_xes
from bpic17.export.exporter import (
    export_cases,
    export_event_log_xes,
    export_summary,
)
from bpic17.explorer.case_detail import (
    case_memberships,
    get_case_events,
    search_cases,
)
from bpic17.models import AnalysisResult
from tests.helpers import make_log


def _make_result(
    code: str,
    case_ids: list[str],
    *,
    evidence: pd.DataFrame | None = None,
    notes: list[str] | None = None,
    denominator: int | None = None,
) -> AnalysisResult:
    return AnalysisResult(
        code=code,
        title=code,
        rule="rule",
        n_cases=len(case_ids),
        denominator=(
            denominator if denominator is not None else len(case_ids)
        ),
        percentage=100.0 if case_ids else None,
        mean_cycle_days=None,
        case_ids=case_ids,
        evidence=evidence,
        notes=notes or [],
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


def test_get_case_events_includes_lifecycle_and_resource():
    df = make_log(
        [
            {
                "case": "C1",
                "activity": "A",
                "timestamp": "2020-01-01 00:00:00",
                "lifecycle": "complete",
                "resource": "R1",
            }
        ]
    )

    events = get_case_events(df, "C1")

    assert events.loc[0, "lifecycle"] == "complete"
    assert events.loc[0, "resource"] == "R1"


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


# ---------------------------------------------------------------------------
# Exporter
# ---------------------------------------------------------------------------


def test_export_summary_round_trip(tmp_path):
    result = _make_result(
        "11.7-C",
        ["C1"],
        notes=["satu", "dua"],
        denominator=2,
    )
    path = tmp_path / "summary.csv"

    export_summary([result], str(path))

    df = pd.read_csv(path)
    assert df.loc[0, "code"] == "11.7-C"
    assert df.loc[0, "n_cases"] == 1
    assert df.loc[0, "denominator"] == 2
    assert df.loc[0, "rule"] == "rule"
    assert df.loc[0, "notes"] == "satu | dua"


def test_export_summary_has_required_columns(tmp_path):
    path = tmp_path / "summary.csv"

    export_summary([_make_result("11.7-C", ["C1"])], str(path))

    df = pd.read_csv(path)
    assert {
        "code",
        "title",
        "rule",
        "n_cases",
        "denominator",
        "percentage",
        "mean_cycle_days",
        "notes",
    }.issubset(df.columns)


def test_export_summary_empty_results_writes_header(tmp_path):
    path = tmp_path / "summary.csv"

    export_summary([], str(path))

    df = pd.read_csv(path)
    assert df.empty
    assert "code" in df.columns
    assert "denominator" in df.columns


def test_export_cases_round_trip(tmp_path):
    result = _make_result("11.7-C", ["C1"], denominator=2)
    path = tmp_path / "cases.csv"

    export_cases(result, str(path))

    df = pd.read_csv(path)
    assert df.loc[0, "case_id"] == "C1"
    assert df.loc[0, "code"] == "11.7-C"
    assert df.loc[0, "denominator"] == 2
    assert df.loc[0, "rule"] == "rule"


def test_export_cases_with_evidence(tmp_path):
    evidence = pd.DataFrame(
        [
            {
                "case_id": "C1",
                "activity": "O_Accepted",
                "timestamp": pd.Timestamp("2020-01-01 00:00:00"),
                "lifecycle": "complete",
                "resource": "R1",
                "position": 0,
                "role": "trigger",
            },
            {
                "case_id": "C1",
                "activity": "O_Accepted",
                "timestamp": pd.Timestamp("2020-01-02 00:00:00"),
                "lifecycle": "complete",
                "resource": "R1",
                "position": 1,
                "role": "trigger",
            },
        ],
        columns=config.EVIDENCE_COLUMNS,
    )
    result = _make_result("11.7-C", ["C1"], evidence=evidence)
    path = tmp_path / "cases.csv"

    export_cases(result, str(path), include_evidence=True)

    df = pd.read_csv(path)
    assert len(df) == 2
    assert set(df["case_id"]) == {"C1"}
    assert set(df["activity"]) == {"O_Accepted"}
    assert df["position"].tolist() == [0, 1]
    assert (df["role"] == "trigger").all()


def test_export_cases_without_evidence_has_minimal_columns(tmp_path):
    evidence = pd.DataFrame(
        [
            {
                "case_id": "C1",
                "activity": "O_Accepted",
                "timestamp": pd.Timestamp("2020-01-01 00:00:00"),
                "lifecycle": "complete",
                "resource": "R1",
                "position": 0,
                "role": "trigger",
            }
        ],
        columns=config.EVIDENCE_COLUMNS,
    )
    result = _make_result("11.7-C", ["C1"], evidence=evidence)
    path = tmp_path / "cases.csv"

    export_cases(result, str(path), include_evidence=False)

    df = pd.read_csv(path)
    assert "activity" not in df.columns
    assert "case_id" in df.columns


def test_export_cases_empty_case_ids(tmp_path):
    result = _make_result("11.7-C", [], denominator=2)
    path = tmp_path / "cases.csv"

    export_cases(result, str(path))

    df = pd.read_csv(path)
    assert df.empty
    assert "case_id" in df.columns


def test_export_uses_utf8_sig(tmp_path):
    summary_path = tmp_path / "summary.csv"
    cases_path = tmp_path / "cases.csv"

    export_summary([_make_result("11.7-C", ["C1"])], str(summary_path))
    export_cases(_make_result("11.7-C", ["C1"]), str(cases_path))

    assert summary_path.read_bytes().startswith(b"\xef\xbb\xbf")
    assert cases_path.read_bytes().startswith(b"\xef\xbb\xbf")


def test_export_event_log_xes_round_trip(tmp_path):
    df = pd.DataFrame(
        {
            config.CASE_ID: pd.Series(["C1", "C1", "C2"], dtype="string"),
            config.ACTIVITY: pd.Series(["A_SUBMITTED", "A_PREACCEPTED", "A_DECLINED"], dtype="string"),
            config.TIMESTAMP: pd.to_datetime(
                ["2011-11-01T10:00:00Z", "2011-11-01T10:05:00Z", "2011-11-02T11:00:00Z"],
                utc=True,
            ),
            config.LIFECYCLE: pd.Series(["COMPLETE", "COMPLETE", "COMPLETE"], dtype="string"),
            "case:AMOUNT_REQ": [15000.0, 15000.0, 20000.0],
            config.ORDER: [0, 1, 2],
            config.ORIGINAL_TIMESTAMP: pd.to_datetime(
                ["2011-11-01 11:00:00", "2011-11-01 11:05:00", "2011-11-02 12:00:00"]
            ),
        }
    )
    out = export_event_log_xes(df, tmp_path / "BPIC2012_A")
    assert out.suffix == ".xes"
    assert out.is_file()

    reloaded, info = load_xes(str(out))
    assert info.n_cases == 2
    assert info.n_events == 3
    assert set(reloaded[config.ACTIVITY]) == {"A_SUBMITTED", "A_PREACCEPTED", "A_DECLINED"}
    assert "case:AMOUNT_REQ" in reloaded.columns
    assert config.ORDER in reloaded.columns


def test_export_event_log_xes_rejects_empty_and_dir(tmp_path):
    import pytest

    with pytest.raises(ValueError, match="kosong"):
        export_event_log_xes(pd.DataFrame(), tmp_path / "empty.xes")

    df = make_log([{"case": "C1", "activity": "A", "timestamp": "2020-01-01"}])
    with pytest.raises(IsADirectoryError):
        export_event_log_xes(df, tmp_path)
