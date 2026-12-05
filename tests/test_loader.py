from pathlib import Path

import pandas as pd
import pytest

from bpic17.core.loader import load_xes, validate_log
from tests.helpers import make_log


def test_load_xes_rejects_non_xes():
    with pytest.raises(ValueError, match="XES"):
        load_xes("not_xes.txt")


def test_validate_log_required_optional_and_invalid_timestamp():
    valid = make_log([{"case": "C1", "activity": "A", "timestamp": "2020-01-01"}])
    assert validate_log(valid).is_valid

    missing = validate_log(valid.drop(columns=["concept:name", "lifecycle:transition"]))
    assert not missing.is_valid
    assert missing.missing_required == ["concept:name"]
    assert missing.missing_optional == ["lifecycle:transition"]
    assert missing.warnings

    invalid = valid.copy()
    invalid["time:timestamp"] = "not-a-date"
    assert not validate_log(invalid).is_valid


def test_load_xes_adds_order_sorts_and_reports_progress(monkeypatch):
    raw = pd.DataFrame(
        {
            "case:concept:name": ["C1", "C1", "C2"],
            "concept:name": ["B", "A", "A"],
            "time:timestamp": ["2020-01-02", "2020-01-01", "2020-01-01"],
        }
    )
    import pm4py

    monkeypatch.setattr(Path, "is_file", lambda _: True)
    monkeypatch.setattr(pm4py, "read_xes", lambda _, **options: raw)
    progress = []
    df, info = load_xes("sample.xes", progress.append)

    assert df["concept:name"].tolist() == ["A", "B", "A"]
    assert df["_order"].tolist() == [1, 0, 2]
    assert (info.n_cases, info.n_events, progress) == (2, 3, [0, 100])


def test_load_xes_preserves_source_order_for_equal_timestamps(monkeypatch):
    raw = pd.DataFrame(
        {
            "case:concept:name": ["C1", "C1"],
            "concept:name": ["O_Cancelled", "O_Accepted"],
            "time:timestamp": ["2020-01-01", "2020-01-01"],
        }
    )
    import pm4py

    monkeypatch.setattr(Path, "is_file", lambda _: True)
    monkeypatch.setattr(pm4py, "read_xes", lambda _, **options: raw)

    df, _ = load_xes("ties.xes")

    assert df["concept:name"].tolist() == ["O_Cancelled", "O_Accepted"]
    assert df["_order"].tolist() == [0, 1]
