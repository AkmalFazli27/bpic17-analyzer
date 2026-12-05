from __future__ import annotations

import hashlib
from types import SimpleNamespace

import pandas as pd
import pytest

from bpic17 import config
from bpic17.mining import preprocess
from bpic17.mining.preprocess import DEFAULT_MAPPING, normalize_mapping, prepare_log
from tests.helpers import make_log


def _raw_log() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "case_id": ["C1", "C1", "C2", "C2"],
            "activity": ["A", "B", "A", "C"],
            "timestamp": pd.to_datetime(
                [
                    "2020-01-01 09:00:00",
                    "2020-01-01 10:00:00",
                    "2020-01-01 11:00:00",
                    "2020-01-01 12:00:00",
                ],
                utc=True,
            ),
        }
    )


def test_prepare_default_mapping(basic_log):
    prepared = prepare_log(basic_log)

    assert prepared.n_cases == 2
    assert prepared.n_events == 3
    assert len(prepared.log) == 2
    assert [event[config.ACTIVITY] for event in prepared.log[0]] == ["A", "B"]
    assert prepared.warnings == []
    assert isinstance(prepared.signature, str) and prepared.signature


def test_prepare_custom_mapping_dict():
    prepared = prepare_log(
        _raw_log(),
        mapping={"case_id": "case_id", "activity": "activity", "timestamp": "timestamp"},
    )

    assert prepared.n_cases == 2
    assert prepared.n_events == 4
    assert [event[config.ACTIVITY] for event in prepared.log[1]] == ["A", "C"]


def test_prepare_accepts_object_mapping():
    mapping = SimpleNamespace(
        case_id="case_id", activity="activity", timestamp="timestamp"
    )

    prepared = prepare_log(_raw_log(), mapping=mapping)

    assert prepared.n_cases == 2
    assert prepared.n_events == 4


def test_prepare_missing_column_raises(basic_log):
    with pytest.raises(ValueError) as excinfo:
        prepare_log(basic_log.drop(columns=[config.ACTIVITY]))

    message = str(excinfo.value)
    assert "activity" in message
    assert config.ACTIVITY in message


def test_prepare_duplicate_roles_raises(basic_log):
    with pytest.raises(ValueError) as excinfo:
        prepare_log(
            basic_log,
            mapping={"case_id": config.CASE_ID, "activity": config.CASE_ID},
        )

    assert "kolom yang sama" in str(excinfo.value)


def test_prepare_rejects_unknown_mapping_key(basic_log):
    with pytest.raises(ValueError):
        normalize_mapping({"case": config.CASE_ID})
    with pytest.raises(ValueError):
        prepare_log(basic_log, mapping={"case": config.CASE_ID})


def test_prepare_rejects_non_string_mapping_value(basic_log):
    with pytest.raises(ValueError):
        normalize_mapping({"case_id": 123})


def test_prepare_invalid_timestamp_raises():
    df = pd.DataFrame(
        {
            config.CASE_ID: ["C1", "C1"],
            config.ACTIVITY: ["A", "B"],
            config.TIMESTAMP: pd.to_datetime(["2020-01-01", None], utc=True),
        }
    )

    with pytest.raises(ValueError) as excinfo:
        prepare_log(df)

    assert "timestamp" in str(excinfo.value).lower()
    assert "1" in str(excinfo.value)


def test_prepare_null_case_or_activity_raises():
    df = pd.DataFrame(
        {
            config.CASE_ID: ["C1", None],
            config.ACTIVITY: ["A", "B"],
            config.TIMESTAMP: pd.to_datetime(["2020-01-01", "2020-01-02"], utc=True),
        }
    )
    with pytest.raises(ValueError) as excinfo:
        prepare_log(df)
    assert "case" in str(excinfo.value).lower()

    df2 = df.copy()
    df2[config.CASE_ID] = ["C1", "C2"]
    df2[config.ACTIVITY] = ["A", None]
    with pytest.raises(ValueError) as excinfo:
        prepare_log(df2)
    assert "activity" in str(excinfo.value).lower()


def test_prepare_empty_log_raises(empty_log):
    with pytest.raises(ValueError):
        prepare_log(empty_log)


def test_prepare_rejects_non_dataframe():
    with pytest.raises(TypeError):
        prepare_log([{"case": "C1"}])
    with pytest.raises(TypeError):
        prepare_log(None)


def test_prepare_warns_on_multiple_lifecycles():
    df = make_log(
        [
            {"case": "C1", "activity": "A", "timestamp": "2020-01-01 09:00:00", "lifecycle": "start"},
            {"case": "C1", "activity": "A", "timestamp": "2020-01-01 10:00:00", "lifecycle": "complete"},
            {"case": "C2", "activity": "B", "timestamp": "2020-01-01 11:00:00", "lifecycle": "complete"},
        ]
    )

    prepared = prepare_log(df)

    assert len(prepared.warnings) == 1
    assert "lifecycle:transition" in prepared.warnings[0]
    assert "complete" in prepared.warnings[0]
    assert "start" in prepared.warnings[0]


def test_prepare_no_warning_single_lifecycle(basic_log):
    assert prepare_log(basic_log).warnings == []


def test_prepare_signature_is_stable(basic_log):
    first = prepare_log(basic_log)
    second = prepare_log(basic_log.copy())

    assert first.signature == second.signature


def test_prepare_signature_changes_when_rows_change(basic_log):
    first = prepare_log(basic_log)
    trimmed = basic_log.iloc[:-1].copy()

    assert prepare_log(trimmed).signature != first.signature


def test_prepare_signature_includes_column_mapping():
    raw = _raw_log()
    first = prepare_log(
        raw,
        mapping={"case_id": "case_id", "activity": "activity", "timestamp": "timestamp"},
    )

    renamed = raw.rename(columns={"activity": "task"}).copy()
    second = prepare_log(
        renamed,
        mapping={"case_id": "case_id", "activity": "task", "timestamp": "timestamp"},
    )

    # Kontrak Bagian 3: signature = hash filter aktif + pemetaan kolom + jumlah
    # case/event, sehingga nama kolom yang berbeda menghasilkan signature beda.
    assert first.signature != second.signature


def test_prepare_does_not_mutate_input(basic_log):
    before = basic_log.copy(deep=True)

    prepare_log(basic_log)

    pd.testing.assert_frame_equal(basic_log, before)


def test_prepare_uses_timestamp_then_order():
    df = make_log(
        [
            {"case": "C1", "activity": "B", "timestamp": "2020-01-01 09:00:00"},
            {"case": "C1", "activity": "A", "timestamp": "2020-01-01 09:00:00"},
        ]
    )

    prepared = prepare_log(df)

    assert [event[config.ACTIVITY] for event in prepared.log[0]] == ["B", "A"]


def test_prepare_converts_once(basic_log, monkeypatch):
    calls: list[int] = []
    original = preprocess.pm4py.convert_to_event_log

    def counting(*args, **kwargs):
        calls.append(1)
        return original(*args, **kwargs)

    monkeypatch.setattr(preprocess.pm4py, "convert_to_event_log", counting)

    prepare_log(basic_log)

    assert calls == [1]


def test_signature_ignores_order_column_values():
    df = make_log(
        [
            {"case": "C1", "activity": "A", "timestamp": "2020-01-01 09:00:00"},
            {"case": "C1", "activity": "B", "timestamp": "2020-01-01 10:00:00"},
        ]
    )
    first = prepare_log(df)

    reordered = df.copy()
    reordered[config.ORDER] = [1, 0]

    # _order hanya memecah seri timestamp; pada log ini urutan trace tetap
    # A -> B setelah sorting, jadi signature harus identik.
    assert prepare_log(reordered).signature == first.signature


def test_prepare_rejects_numeric_timestamp_column():
    df = pd.DataFrame(
        {
            config.CASE_ID: ["C1", "C1"],
            config.ACTIVITY: ["A", "B"],
            config.TIMESTAMP: [1700000000, 1700000100],
        }
    )

    with pytest.raises(ValueError) as excinfo:
        prepare_log(df)

    message = str(excinfo.value)
    assert "timestamp" in message.lower()
    assert config.TIMESTAMP in message


def test_prepare_rejects_non_text_case_id():
    df = pd.DataFrame(
        {
            config.CASE_ID: [1, 2],
            config.ACTIVITY: ["A", "B"],
            config.TIMESTAMP: pd.to_datetime(["2020-01-01", "2020-01-02"], utc=True),
        }
    )

    with pytest.raises(ValueError) as excinfo:
        prepare_log(df)

    message = str(excinfo.value)
    assert "case" in message.lower()
    assert "teks" in message.lower()


def test_prepare_rejects_non_text_activity():
    df = pd.DataFrame(
        {
            config.CASE_ID: ["C1", "C2"],
            config.ACTIVITY: [10, 20],
            config.TIMESTAMP: pd.to_datetime(["2020-01-01", "2020-01-02"], utc=True),
        }
    )

    with pytest.raises(ValueError) as excinfo:
        prepare_log(df)

    assert "activity" in str(excinfo.value).lower()


def test_prepare_accepts_string_case_id():
    df = pd.DataFrame(
        {
            config.CASE_ID: ["1", "2"],
            config.ACTIVITY: ["A", "B"],
            config.TIMESTAMP: pd.to_datetime(["2020-01-01", "2020-01-02"], utc=True),
        }
    )

    prepared = prepare_log(df)

    assert prepared.n_cases == 2


def test_normalize_mapping_defaults():
    assert normalize_mapping(None) == DEFAULT_MAPPING
    assert normalize_mapping({}) == DEFAULT_MAPPING
    assert normalize_mapping({"case_id": "x"}) == {
        **DEFAULT_MAPPING,
        "case_id": "x",
    }
    assert normalize_mapping(SimpleNamespace(activity=None)) == DEFAULT_MAPPING


def test_default_mapping_matches_config():
    assert DEFAULT_MAPPING == {
        "case_id": config.CASE_ID,
        "activity": config.ACTIVITY,
        "timestamp": config.TIMESTAMP,
    }


def test_signature_is_sha256_hex(basic_log):
    signature = prepare_log(basic_log).signature

    assert len(signature) == 64
    int(signature, 16)
    assert hashlib.sha256(b"x").hexdigest() != signature
