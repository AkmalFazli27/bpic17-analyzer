from bpic17.core.durations import case_durations, mean_cycle_days
from tests.helpers import make_log


def test_case_durations_uses_min_max_and_single_event_is_zero():
    df = make_log(
        [
            {"case": "C1", "activity": "B", "timestamp": "2020-01-03"},
            {"case": "C1", "activity": "A", "timestamp": "2020-01-01"},
            {"case": "C2", "activity": "A", "timestamp": "2020-01-01"},
        ]
    )

    durations = case_durations(df)

    assert durations["C1"].total_seconds() == 2 * 86_400
    assert durations["C2"].total_seconds() == 0


def test_mean_cycle_days_all_selected_and_unknown_cases():
    df = make_log(
        [
            {"case": "C1", "activity": "A", "timestamp": "2020-01-01"},
            {"case": "C1", "activity": "B", "timestamp": "2020-01-03"},
            {"case": "C2", "activity": "A", "timestamp": "2020-01-01"},
            {"case": "C2", "activity": "B", "timestamp": "2020-01-02"},
        ]
    )

    assert mean_cycle_days(df) == 1.5
    assert mean_cycle_days(df, ["C1"]) == 2.0
    assert mean_cycle_days(df, []) is None
    assert mean_cycle_days(df, ["unknown"]) is None
