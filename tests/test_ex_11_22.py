from bpic17.analysis.ex_11_22 import run_11_22
from tests.helpers import make_log


def test_cancel_then_other_then_accept_passes_once_with_evidence():
    df = make_log(
        [
            {"case": "C1", "activity": "O_Cancelled", "timestamp": "2020-01-01"},
            {"case": "C1", "activity": "A", "timestamp": "2020-01-02"},
            {"case": "C1", "activity": "O_Accepted", "timestamp": "2020-01-03"},
            {"case": "C1", "activity": "O_Accepted", "timestamp": "2020-01-04"},
        ]
    )

    result = run_11_22(df)

    assert result.n_cases == 1
    assert result.case_ids == ["C1"]
    assert result.details["pairs"] == [("C1", 0, 2)]
    assert result.evidence["role"].tolist() == ["trigger", "match"]


def test_accept_before_cancel_or_cancel_at_end_fails():
    df = make_log(
        [
            {"case": "C1", "activity": "O_Accepted", "timestamp": "2020-01-01"},
            {"case": "C1", "activity": "O_Cancelled", "timestamp": "2020-01-02"},
            {"case": "C2", "activity": "O_Cancelled", "timestamp": "2020-01-01"},
        ]
    )

    result = run_11_22(df)

    assert result.n_cases == 0
    assert result.percentage == 0.0
    assert result.denominator == 2


def test_equal_timestamps_follow_order_column():
    df = make_log(
        [
            {"case": "C1", "activity": "O_Cancelled", "timestamp": "2020-01-01"},
            {"case": "C1", "activity": "O_Accepted", "timestamp": "2020-01-01"},
            {"case": "C2", "activity": "O_Accepted", "timestamp": "2020-01-01"},
            {"case": "C2", "activity": "O_Cancelled", "timestamp": "2020-01-01"},
        ]
    )

    result = run_11_22(df)

    assert result.case_ids == ["C1"]
