from __future__ import annotations

import pandas as pd
import pytest

pytest.importorskip("PySide6")

from bpic17.gui.widgets.case_table import CaseTable


def test_case_table_empty(qt_app):
    table = CaseTable()
    assert table.count_label.text() == "0 case"
    assert table.table_model.rowCount() == 0
    assert table.selected_case() is None


def test_case_table_set_cases_list(qt_app):
    table = CaseTable()
    cases = ["Case_001", "Case_002", "Case_003"]
    table.set_cases(cases)

    assert table.count_label.text() == "3 case"
    assert table.table_model.rowCount() == 3
    assert list(table.raw_dataframe["case_id"]) == cases


def test_case_table_filter_case_insensitive(qt_app):
    table = CaseTable()
    table.set_cases(["Application_100", "Application_200", "Offer_100"])

    table.set_filter("app")
    assert table.table_model.rowCount() == 2
    assert "2 / 3 case" in table.count_label.text()

    table.set_filter("100")
    assert table.table_model.rowCount() == 2

    table.set_filter("non_existent")
    assert table.table_model.rowCount() == 0
    assert "0 / 3 case" in table.count_label.text()

    table.set_filter("")
    assert table.table_model.rowCount() == 3


def test_case_table_selection_signal_and_method(qt_app):
    table = CaseTable()
    table.set_cases(["C1", "C2", "C3"])

    received = []
    table.case_selected.connect(received.append)

    assert table.select_case_id("C2")
    assert received == ["C2"]
    assert table.selected_case() == "C2"

    assert not table.select_case_id("Unknown")


def test_case_table_large_dataset_performance(qt_app):
    table = CaseTable()
    large_cases = [f"Application_{i}" for i in range(10000)]
    table.set_cases(large_cases)

    assert table.table_model.rowCount() == 10000
    assert table.count_label.text() == "10,000 case"

    table.set_filter("999")
    # Substring matching 999: 999, 1999, 2999, ... 9990-9999
    assert table.table_model.rowCount() > 0
    assert " / 10,000 case" in table.count_label.text()


def test_case_table_dataframe_input_and_clear(qt_app):
    table = CaseTable()
    df = pd.DataFrame({"case_id": ["C1", "C2"], "duration_days": [1.5, 3.2]})
    table.set_cases(df)

    assert table.table_model.rowCount() == 2
    assert table.table_model.columnCount() == 2

    table.clear()
    assert table.table_model.rowCount() == 0
    assert table.count_label.text() == "0 case"
