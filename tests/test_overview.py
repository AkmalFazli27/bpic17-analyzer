from bpic17.core.overview import build_overview
from tests.helpers import make_log


def test_overview_counts_range_and_duration_table():
    df = make_log(
        [
            {"case": "C1", "activity": "A", "timestamp": "2020-01-01"},
            {"case": "C1", "activity": "B", "timestamp": "2020-01-03"},
            {"case": "C2", "activity": "A", "timestamp": "2020-01-02"},
        ]
    )

    stats = build_overview(df)

    assert (stats.n_cases, stats.n_events) == (2, 3)
    assert stats.activity_counts["A"] == 2
    assert stats.mean_cycle_days == 1.0
    assert list(stats.case_durations.columns) == ["case_id", "duration_days"]


def test_overview_empty_log():
    stats = build_overview(make_log([]))

    assert stats.n_cases == stats.n_events == 0
    assert stats.start_time is stats.end_time is None
    assert stats.mean_cycle_days is None
