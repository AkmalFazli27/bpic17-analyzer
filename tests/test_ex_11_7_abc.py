from __future__ import annotations

import pandas as pd
import pytest

from bpic17 import config
from bpic17.analysis import ex_11_7_abc
from bpic17.analysis.ex_11_7_abc import run_abc
from bpic17.core.filters_contains import filter_contains
from tests.helpers import make_log


def _reference_mean_cycle_days(
    df: pd.DataFrame,
    case_ids: list[str] | None = None,
) -> float | None:
    """Test double untuk helper durasi milik A1.

    Implementasi produksi tetap memakai ``bpic17.core.durations.mean_cycle_days``.
    Test double ini menjaga unit test A2 tetap dapat berjalan selama helper A1
    belum tersedia, tanpa menyalin logika durasi ke modul produksi.
    """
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


@pytest.fixture(autouse=True)
def use_reference_durations(monkeypatch):
    """Isolasi test A2 dari stub ``mean_cycle_days`` milik A1."""
    monkeypatch.setattr(
        ex_11_7_abc,
        "mean_cycle_days",
        _reference_mean_cycle_days,
    )


def _two_case_log() -> pd.DataFrame:
    return make_log(
        [
            {
                "case": "C1",
                "activity": "A",
                "timestamp": "2020-01-01 00:00:00",
            },
            {
                "case": "C1",
                "activity": config.ACT_O_ACCEPTED,
                "timestamp": "2020-01-02 00:00:00",
            },
            {
                "case": "C1",
                "activity": "B",
                "timestamp": "2020-01-03 00:00:00",
            },
            {
                "case": "C2",
                "activity": "A",
                "timestamp": "2020-01-01 00:00:00",
            },
            {
                "case": "C2",
                "activity": "B",
                "timestamp": "2020-01-02 00:00:00",
            },
        ]
    )


def _accepted_twice_log() -> pd.DataFrame:
    return make_log(
        [
            {
                "case": "C1",
                "activity": config.ACT_O_ACCEPTED,
                "timestamp": "2020-01-01 00:00:00",
            },
            {
                "case": "C1",
                "activity": config.ACT_O_ACCEPTED,
                "timestamp": "2020-01-02 00:00:00",
            },
            {
                "case": "C2",
                "activity": "A",
                "timestamp": "2020-01-01 00:00:00",
            },
        ]
    )


# ---------------------------------------------------------------------------
# filter_contains
# ---------------------------------------------------------------------------


def test_filter_contains_counts_case_once():
    df = make_log(
        [
            {
                "case": "C1",
                "activity": config.ACT_O_ACCEPTED,
                "timestamp": "2020-01-01 00:00:00",
            },
            {
                "case": "C1",
                "activity": config.ACT_O_ACCEPTED,
                "timestamp": "2020-01-02 00:00:00",
            },
            {
                "case": "C2",
                "activity": "A",
                "timestamp": "2020-01-01 00:00:00",
            },
        ]
    )

    assert filter_contains(df, config.ACT_O_ACCEPTED) == ["C1"]


def test_filter_contains_strips_activity_whitespace():
    df = make_log(
        [
            {
                "case": "C1",
                "activity": "  O_Accepted  ",
                "timestamp": "2020-01-01 00:00:00",
            },
            {
                "case": "C2",
                "activity": "O_Accepted Extra",
                "timestamp": "2020-01-01 00:00:00",
            },
        ]
    )

    assert filter_contains(df, " O_Accepted ") == ["C1"]


def test_filter_contains_unknown_activity_returns_empty():
    df = make_log(
        [
            {
                "case": "C1",
                "activity": "A",
                "timestamp": "2020-01-01 00:00:00",
            }
        ]
    )

    assert filter_contains(df, config.ACT_O_ACCEPTED) == []


def test_filter_contains_empty_log():
    assert filter_contains(make_log([]), config.ACT_O_ACCEPTED) == []


def test_filter_contains_does_not_modify_input():
    df = make_log(
        [
            {
                "case": "C1",
                "activity": config.ACT_O_ACCEPTED,
                "timestamp": "2020-01-01 00:00:00",
            },
            {
                "case": "C2",
                "activity": "A",
                "timestamp": "2020-01-01 00:00:00",
            },
        ]
    )
    before = df.copy(deep=True)

    filter_contains(df, config.ACT_O_ACCEPTED)

    pd.testing.assert_frame_equal(df, before)
    assert len(df) == len(before)


# ---------------------------------------------------------------------------
# 11.7 A, B, C
# ---------------------------------------------------------------------------


def test_run_abc_codes_and_total_case():
    results = run_abc(_two_case_log())

    assert [result.code for result in results] == [
        "11.7-A",
        "11.7-B",
        "11.7-C",
    ]

    result_a = results[0]
    assert result_a.n_cases == 2
    assert result_a.denominator == 2
    assert result_a.percentage == pytest.approx(100.0)
    assert result_a.mean_cycle_days is None
    assert set(result_a.case_ids) == {"C1", "C2"}
    assert result_a.details["unit"] == "cases"


def test_run_abc_mean_cycle_time_all_cases():
    result_b = run_abc(_two_case_log())[1]

    assert result_b.n_cases == 2
    assert result_b.denominator == 2
    assert result_b.percentage is None
    assert result_b.mean_cycle_days == pytest.approx(1.5)
    assert result_b.details["unit"] == "days"


def test_run_abc_c_successful_cases():
    result_c = run_abc(_two_case_log())[2]

    assert result_c.n_cases == 1
    assert result_c.case_ids == ["C1"]
    assert result_c.denominator == 2
    assert result_c.percentage == pytest.approx(50.0)
    assert result_c.mean_cycle_days == pytest.approx(2.0)
    assert config.ACT_O_ACCEPTED in result_c.rule


def test_run_abc_c_multiple_accepted_counted_once():
    result_c = run_abc(_accepted_twice_log())[2]

    assert result_c.n_cases == 1
    assert result_c.case_ids == ["C1"]
    assert result_c.percentage == pytest.approx(50.0)
    assert result_c.mean_cycle_days == pytest.approx(1.0)
    assert len(result_c.evidence) == 2
    assert set(result_c.evidence["case_id"]) == {"C1"}
    assert (result_c.evidence["role"] == "trigger").all()


def test_run_abc_c_no_accepted():
    df = make_log(
        [
            {
                "case": "C1",
                "activity": "A",
                "timestamp": "2020-01-01 00:00:00",
            },
            {
                "case": "C1",
                "activity": "B",
                "timestamp": "2020-01-02 00:00:00",
            },
        ]
    )

    result_c = run_abc(df)[2]

    assert result_c.n_cases == 0
    assert result_c.case_ids == []
    assert result_c.denominator == 1
    assert result_c.percentage == pytest.approx(0.0)
    assert result_c.mean_cycle_days is None
    assert isinstance(result_c.evidence, pd.DataFrame)
    assert result_c.evidence.empty
    assert list(result_c.evidence.columns) == config.EVIDENCE_COLUMNS


def test_run_abc_empty_log():
    results = run_abc(make_log([]))

    assert [result.code for result in results] == [
        "11.7-A",
        "11.7-B",
        "11.7-C",
    ]
    for result in results:
        assert result.n_cases == 0
        assert result.denominator == 0
        assert result.percentage is None
        assert result.mean_cycle_days is None
        assert result.case_ids == []

    assert results[0].evidence is None
    assert results[1].evidence is None
    assert isinstance(results[2].evidence, pd.DataFrame)
    assert results[2].evidence.empty
    assert list(results[2].evidence.columns) == config.EVIDENCE_COLUMNS


def test_run_abc_single_case():
    df = make_log(
        [
            {
                "case": "C1",
                "activity": config.ACT_O_ACCEPTED,
                "timestamp": "2020-01-01 00:00:00",
            },
            {
                "case": "C1",
                "activity": "B",
                "timestamp": "2020-01-04 00:00:00",
            },
        ]
    )

    result_a, result_b, result_c = run_abc(df)

    assert result_a.n_cases == 1
    assert result_b.mean_cycle_days == pytest.approx(3.0)
    assert result_c.n_cases == 1
    assert result_c.case_ids == ["C1"]
    assert result_c.percentage == pytest.approx(100.0)
    assert result_c.mean_cycle_days == pytest.approx(3.0)


def test_run_abc_single_event_case_has_zero_cycle_time():
    df = make_log(
        [
            {
                "case": "C1",
                "activity": config.ACT_O_ACCEPTED,
                "timestamp": "2020-01-01 00:00:00",
            }
        ]
    )

    result_b, result_c = run_abc(df)[1:]

    assert result_b.mean_cycle_days == pytest.approx(0.0)
    assert result_c.mean_cycle_days == pytest.approx(0.0)


def test_run_abc_c_mean_uses_full_trace():
    df = make_log(
        [
            {
                "case": "C1",
                "activity": config.ACT_O_ACCEPTED,
                "timestamp": "2020-01-01 00:00:00",
            },
            {
                "case": "C1",
                "activity": "A",
                "timestamp": "2020-01-02 00:00:00",
            },
            {
                "case": "C1",
                "activity": "B",
                "timestamp": "2020-01-05 00:00:00",
            },
        ]
    )

    result_c = run_abc(df)[2]

    # Jika event difilter sebelum menghitung durasi, hasilnya akan 0 hari.
    assert result_c.mean_cycle_days == pytest.approx(4.0)


def test_run_abc_c_evidence_has_trigger_role_and_full_trace_positions():
    df = make_log(
        [
            {
                "case": "C1",
                "activity": "A",
                "timestamp": "2020-01-01 00:00:00",
            },
            {
                "case": "C1",
                "activity": config.ACT_O_ACCEPTED,
                "timestamp": "2020-01-02 00:00:00",
            },
            {
                "case": "C1",
                "activity": config.ACT_O_ACCEPTED,
                "timestamp": "2020-01-03 00:00:00",
            },
            {
                "case": "C2",
                "activity": config.ACT_O_ACCEPTED,
                "timestamp": "2020-01-01 00:00:00",
            },
        ]
    )

    evidence = run_abc(df)[2].evidence

    assert list(evidence.columns) == config.EVIDENCE_COLUMNS
    assert set(evidence["case_id"]) == {"C1", "C2"}
    assert (evidence["activity"] == config.ACT_O_ACCEPTED).all()
    assert (evidence["role"] == "trigger").all()
    assert evidence.loc[evidence["case_id"] == "C1", "position"].tolist() == [
        1,
        2,
    ]
    assert evidence.loc[evidence["case_id"] == "C2", "position"].tolist() == [
        0
    ]


def test_run_abc_c_evidence_handles_missing_optional_columns():
    df = make_log(
        [
            {
                "case": "C1",
                "activity": config.ACT_O_ACCEPTED,
                "timestamp": "2020-01-01 00:00:00",
            }
        ]
    ).drop(columns=[config.LIFECYCLE, config.RESOURCE])

    evidence = run_abc(df)[2].evidence

    assert list(evidence.columns) == config.EVIDENCE_COLUMNS
    assert evidence["lifecycle"].isna().all()
    assert evidence["resource"].isna().all()


def test_run_abc_c_evidence_handles_missing_order_column():
    df = _accepted_twice_log().drop(columns=[config.ORDER])

    evidence = run_abc(df)[2].evidence

    assert evidence["position"].tolist() == [0, 1]


def test_run_abc_denominator_is_all_cases():
    result_c = run_abc(_two_case_log())[2]

    assert result_c.n_cases == 1
    assert result_c.denominator == 2
    assert result_c.denominator != result_c.n_cases


def test_run_abc_does_not_modify_input():
    df = _two_case_log()
    before = df.copy(deep=True)

    run_abc(df)

    pd.testing.assert_frame_equal(df, before)


def test_run_abc_uses_mean_cycle_days_helper(monkeypatch):
    df = _two_case_log()
    calls: list[tuple[bool, list[str] | None]] = []

    def spy(frame: pd.DataFrame, case_ids=None) -> float:
        calls.append(
            (
                frame is df,
                None if case_ids is None else list(case_ids),
            )
        )
        return 1.25

    monkeypatch.setattr(ex_11_7_abc, "mean_cycle_days", spy)

    results = run_abc(df)

    assert calls == [(True, None), (True, ["C1"])]
    assert results[1].mean_cycle_days == pytest.approx(1.25)
    assert results[2].mean_cycle_days == pytest.approx(1.25)


def test_run_abc_c_notes_explain_case_once_and_full_trace():
    result_c = run_abc(_two_case_log())[2]
    notes = " ".join(result_c.notes).lower()

    assert "satu kali" in notes
    assert "seluruh event" in notes
    assert "denominator" in notes


def test_run_11_7_combines_abc_and_de_without_duplicating(monkeypatch):
    from bpic17.analysis import ex_11_7

    df = _two_case_log()
    seen: list[str] = []

    def spy_abc(frame: pd.DataFrame):
        seen.append("abc")
        return [object(), object(), object()]

    def spy_de(frame: pd.DataFrame):
        seen.append("de")
        return [object(), object()]

    monkeypatch.setattr(ex_11_7, "run_abc", spy_abc)
    monkeypatch.setattr(ex_11_7, "run_de", spy_de)

    combined = ex_11_7.run_11_7(df)

    assert seen == ["abc", "de"]
    assert len(combined) == 5


def test_real_mean_cycle_days_available_when_a1_ready():
    from bpic17.core.durations import mean_cycle_days as real_mean_cycle_days

    df = _two_case_log()
    try:
        value = real_mean_cycle_days(df)
    except NotImplementedError:
        pytest.skip("mean_cycle_days milik A1 belum tersedia")

    assert value == pytest.approx(1.5)
