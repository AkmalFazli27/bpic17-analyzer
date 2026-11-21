from __future__ import annotations

import pandas as pd

from bpic17 import config
from bpic17.core.filters_endpoint import filter_endpoint
from tests.helpers import make_log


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
