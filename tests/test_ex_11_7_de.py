from __future__ import annotations

import pandas as pd
import pytest

from bpic17 import config
from bpic17.analysis import ex_11_7_de
from bpic17.analysis.ex_11_7_de import run_de
from bpic17.core.filters_endpoint import filter_endpoint
from tests.helpers import make_log


def _reference_mean_cycle_days(
    df: pd.DataFrame,
    case_ids: list[str] | None = None,
) -> float | None:
    """Test double untuk helper durasi milik A1."""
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
    """Isolasi test A3 dari stub ``mean_cycle_days`` milik A1."""
    monkeypatch.setattr(
        ex_11_7_de,
        "mean_cycle_days",
        _reference_mean_cycle_days,
    )


# ---------------------------------------------------------------------------
# filter_endpoint
# ---------------------------------------------------------------------------


def test_endpoint_selects_last_event():
    df = make_log(
        [
            {
                "case": "C1",
                "activity": "A",
                "timestamp": "2020-01-01 00:00:00",
            },
            {
                "case": "C1",
                "activity": config.ACT_O_CANCELLED,
                "timestamp": "2020-01-02 00:00:00",
            },
            {
                "case": "C2",
                "activity": config.ACT_O_CANCELLED,
                "timestamp": "2020-01-01 00:00:00",
            },
            {
                "case": "C2",
                "activity": "A",
                "timestamp": "2020-01-02 00:00:00",
            },
        ]
    )

    assert filter_endpoint(df, config.ACT_O_CANCELLED) == ["C1"]


def test_endpoint_tie_uses_order():
    df = make_log(
        [
            {
                "case": "C1",
                "activity": config.ACT_O_CANCELLED,
                "timestamp": "2020-01-01 00:00:00",
            },
            {
                "case": "C1",
                "activity": "A",
                "timestamp": "2020-01-01 00:00:00",
            },
        ]
    )

    assert filter_endpoint(df, config.ACT_O_CANCELLED) == []


def test_endpoint_tie_uses_order_when_target_is_last():
    df = make_log(
        [
            {
                "case": "C1",
                "activity": "A",
                "timestamp": "2020-01-01 00:00:00",
            },
            {
                "case": "C1",
                "activity": config.ACT_O_CANCELLED,
                "timestamp": "2020-01-01 00:00:00",
            },
        ]
    )

    assert filter_endpoint(df, config.ACT_O_CANCELLED) == ["C1"]


def test_endpoint_activity_is_case_insensitive_and_stripped():
    df = make_log(
        [
            {
                "case": "C1",
                "activity": "A",
                "timestamp": "2020-01-01 00:00:00",
            },
            {
                "case": "C1",
                "activity": "  o_cancelled  ",
                "timestamp": "2020-01-02 00:00:00",
            },
        ]
    )

    assert filter_endpoint(df, config.ACT_O_CANCELLED) == ["C1"]


def test_endpoint_activity_not_found():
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

    assert filter_endpoint(df, config.ACT_O_CANCELLED) == []


def test_endpoint_empty_log():
    assert filter_endpoint(make_log([]), config.ACT_O_CANCELLED) == []


def test_endpoint_handles_missing_order_column():
    df = make_log(
        [
            {
                "case": "C1",
                "activity": "A",
                "timestamp": "2020-01-01 00:00:00",
            },
            {
                "case": "C1",
                "activity": config.ACT_O_CANCELLED,
                "timestamp": "2020-01-02 00:00:00",
            },
        ]
    ).drop(columns=[config.ORDER])

    assert filter_endpoint(df, config.ACT_O_CANCELLED) == ["C1"]


def test_endpoint_does_not_modify_input():
    df = make_log(
        [
            {
                "case": "C1",
                "activity": "A",
                "timestamp": "2020-01-01 00:00:00",
            },
            {
                "case": "C1",
                "activity": config.ACT_O_CANCELLED,
                "timestamp": "2020-01-02 00:00:00",
            },
        ]
    )
    before = df.copy(deep=True)

    filter_endpoint(df, config.ACT_O_CANCELLED)

    pd.testing.assert_frame_equal(df, before)


# ---------------------------------------------------------------------------
# 11.7 D dan E
# ---------------------------------------------------------------------------


def test_run_de_d_and_e_not_exclusive():
    df = make_log(
        [
            {
                "case": "C1",
                "activity": config.ACT_O_REFUSED,
                "timestamp": "2020-01-01 00:00:00",
            },
            {
                "case": "C1",
                "activity": config.ACT_O_ACCEPTED,
                "timestamp": "2020-01-02 00:00:00",
            },
            {
                "case": "C2",
                "activity": config.ACT_O_CANCELLED,
                "timestamp": "2020-01-01 00:00:00",
            },
            {
                "case": "C2",
                "activity": "A",
                "timestamp": "2020-01-02 00:00:00",
            },
        ]
    )

    results = run_de(df)

    assert [result.code for result in results] == ["11.7-D", "11.7-E"]
    assert results[0].n_cases == 1
    assert results[0].case_ids == ["C1"]
    assert results[0].denominator == 2
    assert results[0].percentage == pytest.approx(50.0)
    assert results[0].mean_cycle_days == pytest.approx(1.0)
    assert results[1].n_cases == 0
    assert results[1].case_ids == []
    assert results[1].denominator == 2
    assert results[1].percentage == pytest.approx(0.0)
    assert results[1].mean_cycle_days is None


def test_run_de_e_cancel_last_counts():
    df = make_log(
        [
            {
                "case": "C1",
                "activity": "A",
                "timestamp": "2020-01-01 00:00:00",
            },
            {
                "case": "C1",
                "activity": config.ACT_O_CANCELLED,
                "timestamp": "2020-01-02 00:00:00",
            },
            {
                "case": "C2",
                "activity": "A",
                "timestamp": "2020-01-01 00:00:00",
            },
        ]
    )

    results = run_de(df)

    assert results[1].n_cases == 1
    assert results[1].case_ids == ["C1"]
    assert results[1].denominator == 2
    assert results[1].percentage == pytest.approx(50.0)
    assert results[1].mean_cycle_days == pytest.approx(1.0)


def test_run_de_e_cancel_midtrace_not_counted():
    df = make_log(
        [
            {
                "case": "C1",
                "activity": config.ACT_O_CANCELLED,
                "timestamp": "2020-01-01 00:00:00",
            },
            {
                "case": "C1",
                "activity": "A",
                "timestamp": "2020-01-02 00:00:00",
            },
        ]
    )

    results = run_de(df)

    assert results[1].n_cases == 0
    assert results[1].case_ids == []


def test_run_de_d_evidence_role_trigger():
    df = make_log(
        [
            {
                "case": "C1",
                "activity": config.ACT_O_REFUSED,
                "timestamp": "2020-01-01 00:00:00",
            },
            {
                "case": "C1",
                "activity": "A",
                "timestamp": "2020-01-02 00:00:00",
            },
            {
                "case": "C1",
                "activity": config.ACT_O_REFUSED,
                "timestamp": "2020-01-03 00:00:00",
            },
        ]
    )

    result = run_de(df)[0]
    evidence = result.evidence

    assert result.n_cases == 1
    assert list(evidence.columns) == config.EVIDENCE_COLUMNS
    assert len(evidence) == 2
    assert (evidence["activity"] == config.ACT_O_REFUSED).all()
    assert (evidence["role"] == "trigger").all()
    assert evidence["position"].tolist() == [0, 2]


def test_run_de_e_evidence_is_last_cancel_only():
    df = make_log(
        [
            {
                "case": "C1",
                "activity": config.ACT_O_CANCELLED,
                "timestamp": "2020-01-01 00:00:00",
            },
            {
                "case": "C1",
                "activity": "A",
                "timestamp": "2020-01-02 00:00:00",
            },
            {
                "case": "C1",
                "activity": config.ACT_O_CANCELLED,
                "timestamp": "2020-01-03 00:00:00",
            },
        ]
    )

    evidence = run_de(df)[1].evidence

    assert len(evidence) == 1
    assert evidence.iloc[0]["activity"] == config.ACT_O_CANCELLED
    assert evidence.iloc[0]["timestamp"] == pd.Timestamp(
        "2020-01-03 00:00:00"
    )
    assert evidence.iloc[0]["position"] == 2
    assert evidence.iloc[0]["role"] == "trigger"


def test_run_de_mean_uses_full_trace():
    df = make_log(
        [
            {
                "case": "C1",
                "activity": config.ACT_O_REFUSED,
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

    result_d = run_de(df)[0]

    # Jika event difilter sebelum menghitung durasi, hasilnya akan 0 hari.
    assert result_d.mean_cycle_days == pytest.approx(4.0)


def test_run_de_empty_log():
    results = run_de(make_log([]))

    assert [result.code for result in results] == ["11.7-D", "11.7-E"]
    for result in results:
        assert result.n_cases == 0
        assert result.denominator == 0
        assert result.percentage is None
        assert result.mean_cycle_days is None
        assert result.case_ids == []
        assert isinstance(result.evidence, pd.DataFrame)
        assert result.evidence.empty
        assert list(result.evidence.columns) == config.EVIDENCE_COLUMNS


def test_run_de_denominator_is_all_cases():
    df = make_log(
        [
            {
                "case": "C1",
                "activity": config.ACT_O_REFUSED,
                "timestamp": "2020-01-01 00:00:00",
            },
            {
                "case": "C2",
                "activity": "A",
                "timestamp": "2020-01-01 00:00:00",
            },
        ]
    )

    result_d = run_de(df)[0]

    assert result_d.n_cases == 1
    assert result_d.denominator == 2
    assert result_d.percentage == pytest.approx(50.0)


def test_run_de_does_not_modify_input():
    df = make_log(
        [
            {
                "case": "C1",
                "activity": config.ACT_O_REFUSED,
                "timestamp": "2020-01-01 00:00:00",
            },
            {
                "case": "C1",
                "activity": "A",
                "timestamp": "2020-01-02 00:00:00",
            },
        ]
    )
    before = df.copy(deep=True)

    run_de(df)

    pd.testing.assert_frame_equal(df, before)


def test_run_de_uses_mean_cycle_days_helper(monkeypatch):
    df = make_log(
        [
            {
                "case": "C1",
                "activity": config.ACT_O_REFUSED,
                "timestamp": "2020-01-01 00:00:00",
            },
            {
                "case": "C1",
                "activity": "A",
                "timestamp": "2020-01-02 00:00:00",
            },
            {
                "case": "C2",
                "activity": "A",
                "timestamp": "2020-01-01 00:00:00",
            },
            {
                "case": "C2",
                "activity": config.ACT_O_CANCELLED,
                "timestamp": "2020-01-02 00:00:00",
            },
        ]
    )
    calls: list[tuple[bool, list[str] | None]] = []

    def spy(frame: pd.DataFrame, case_ids=None) -> float:
        calls.append(
            (
                frame is df,
                None if case_ids is None else list(case_ids),
            )
        )
        return 1.25

    monkeypatch.setattr(ex_11_7_de, "mean_cycle_days", spy)

    results = run_de(df)

    assert calls == [(True, ["C1"]), (True, ["C2"])]
    assert results[0].mean_cycle_days == pytest.approx(1.25)
    assert results[1].mean_cycle_days == pytest.approx(1.25)


def test_run_de_notes_explain_non_exclusive_and_endpoint():
    df = make_log(
        [
            {
                "case": "C1",
                "activity": config.ACT_O_REFUSED,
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
            {
                "case": "C2",
                "activity": config.ACT_O_CANCELLED,
                "timestamp": "2020-01-02 00:00:00",
            },
        ]
    )

    results = run_de(df)
    notes_d = " ".join(results[0].notes).lower()
    notes_e = " ".join(results[1].notes).lower()

    assert "tidak" in notes_d
    assert "eksklusif" in notes_d
    assert "event terakhir" in notes_e


def test_run_de_rule_mentions_activities():
    df = make_log(
        [
            {
                "case": "C1",
                "activity": config.ACT_O_REFUSED,
                "timestamp": "2020-01-01 00:00:00",
            },
            {
                "case": "C1",
                "activity": config.ACT_O_CANCELLED,
                "timestamp": "2020-01-02 00:00:00",
            },
        ]
    )

    results = run_de(df)

    assert config.ACT_O_REFUSED in results[0].rule
    assert config.ACT_O_CANCELLED in results[1].rule


def test_run_de_evidence_handles_missing_optional_columns():
    df = make_log(
        [
            {
                "case": "C1",
                "activity": config.ACT_O_REFUSED,
                "timestamp": "2020-01-01 00:00:00",
            },
            {
                "case": "C1",
                "activity": config.ACT_O_REFUSED,
                "timestamp": "2020-01-02 00:00:00",
            },
        ]
    ).drop(columns=[config.LIFECYCLE, config.RESOURCE])

    evidence = run_de(df)[0].evidence

    assert list(evidence.columns) == config.EVIDENCE_COLUMNS
    assert evidence["lifecycle"].isna().all()
    assert evidence["resource"].isna().all()


def test_real_mean_cycle_days_available_when_a1_ready():
    from bpic17.core.durations import mean_cycle_days as real_mean_cycle_days

    df = make_log(
        [
            {
                "case": "C1",
                "activity": config.ACT_O_REFUSED,
                "timestamp": "2020-01-01 00:00:00",
            },
            {
                "case": "C1",
                "activity": "A",
                "timestamp": "2020-01-02 00:00:00",
            },
        ]
    )
    try:
        value = real_mean_cycle_days(df)
    except NotImplementedError:
        pytest.skip("mean_cycle_days milik A1 belum tersedia")

    assert value == pytest.approx(1.0)
