from __future__ import annotations

import pandas as pd
import pytest

pytest.importorskip("PySide6")

from bpic17.gui.widgets.timeline_view import TimelineView
from tests.helpers import make_log


def test_timeline_view_empty(qt_app):
    view = TimelineView()
    assert view.current_case_id is None
    assert view.table_model.rowCount() == 0
    assert "0 event" in view.event_count_label.text()
    assert "Belum ada case" in view.case_info_label.text()


def test_timeline_view_set_events_explicit(qt_app):
    view = TimelineView()
    events = pd.DataFrame(
        [
            {
                "case_id": "C1",
                "activity": "Start",
                "timestamp": "2020-01-01 09:00:00",
                "lifecycle": "complete",
                "resource": "User1",
                "position": 0,
                "role": "event",
            },
            {
                "case_id": "C1",
                "activity": "End",
                "timestamp": "2020-01-01 10:00:00",
                "lifecycle": "complete",
                "resource": "User2",
                "position": 1,
                "role": "event",
            },
        ]
    )
    view.set_events(events, case_id="C1")

    assert view.current_case_id == "C1"
    assert view.table_model.rowCount() == 2
    assert "Case: C1" in view.case_info_label.text()
    assert "2 event" in view.event_count_label.text()


def test_timeline_view_load_case_from_log(qt_app):
    view = TimelineView()
    log = make_log(
        [
            {"case": "C1", "activity": "ActA", "timestamp": "2020-01-01 09:00:00"},
            {"case": "C1", "activity": "ActB", "timestamp": "2020-01-01 11:00:00"},
            {"case": "C2", "activity": "ActC", "timestamp": "2020-01-01 12:00:00"},
        ]
    )
    view.load_case(log, "C1")

    assert view.current_case_id == "C1"
    assert view.table_model.rowCount() == 2
    assert "Case: C1" in view.case_info_label.text()

    # Load non-existent case
    view.load_case(log, "NonExistent")
    assert view.table_model.rowCount() == 0
    assert "0 event (kosong)" in view.event_count_label.text()


def test_timeline_view_handles_none_and_clear(qt_app):
    view = TimelineView()
    events = pd.DataFrame(
        [
            {
                "case_id": "C1",
                "activity": "ActA",
                "timestamp": None,
                "lifecycle": None,
                "resource": None,
                "position": 0,
                "role": "event",
            }
        ]
    )
    view.set_events(events, case_id="C1")
    assert view.table_model.rowCount() == 1

    view.clear()
    assert view.current_case_id is None
    assert view.table_model.rowCount() == 0
    assert "Belum ada case" in view.case_info_label.text()
