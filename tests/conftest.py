from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

from tests.helpers import make_log


@pytest.fixture
def empty_log():
    return make_log([])


@pytest.fixture
def basic_log():
    return make_log(
        [
            {"case": "C1", "activity": "A", "timestamp": "2020-01-01 09:00:00"},
            {"case": "C1", "activity": "B", "timestamp": "2020-01-02 09:00:00"},
            {"case": "C2", "activity": "A", "timestamp": "2020-01-01 10:00:00"},
        ]
    )


@pytest.fixture
def accepted_twice_log():
    return make_log(
        [
            {"case": "C1", "activity": "O_Accepted", "timestamp": "2020-01-01 00:00:00"},
            {"case": "C1", "activity": "O_Accepted", "timestamp": "2020-01-02 00:00:00"},
        ]
    )


@pytest.fixture
def fraud_same_resource_log():
    return make_log(
        [
            {
                "case": "C1",
                "activity": "W_Assess Potential Fraud",
                "timestamp": "2020-01-01 00:00:00",
                "lifecycle": "complete",
                "resource": "R1",
            },
            {
                "case": "C1",
                "activity": "W_Assess Potential Fraud",
                "timestamp": "2020-01-02 00:00:00",
                "lifecycle": "complete",
                "resource": "R1",
            },
        ]
    )


@pytest.fixture
def fraud_diff_resource_log():
    return make_log(
        [
            {
                "case": "C1",
                "activity": "W_Assess Potential Fraud",
                "timestamp": "2020-01-01 00:00:00",
                "lifecycle": "complete",
                "resource": "R1",
            },
            {
                "case": "C1",
                "activity": "W_Assess Potential Fraud",
                "timestamp": "2020-01-02 00:00:00",
                "lifecycle": "complete",
                "resource": "R2",
            },
        ]
    )


@pytest.fixture
def fraud_empty_resource_log():
    return make_log(
        [
            {
                "case": "C1",
                "activity": "W_Assess Potential Fraud",
                "timestamp": "2020-01-01 00:00:00",
                "lifecycle": "complete",
                "resource": "",
            },
            {
                "case": "C1",
                "activity": "W_Assess Potential Fraud",
                "timestamp": "2020-01-02 00:00:00",
                "lifecycle": "complete",
                "resource": "   ",
            },
        ]
    )


@pytest.fixture
def cancel_then_accepted_log():
    return make_log(
        [
            {"case": "C1", "activity": "O_Cancelled", "timestamp": "2020-01-01 00:00:00"},
            {"case": "C1", "activity": "A", "timestamp": "2020-01-02 00:00:00"},
            {"case": "C1", "activity": "O_Accepted", "timestamp": "2020-01-03 00:00:00"},
        ]
    )


@pytest.fixture
def same_timestamp_log():
    return make_log(
        [
            {"case": "C1", "activity": "O_Cancelled", "timestamp": "2020-01-01 00:00:00"},
            {"case": "C1", "activity": "A", "timestamp": "2020-01-01 00:00:00"},
        ]
    )


@pytest.fixture(scope="session")
def qt_app():
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    yield app
