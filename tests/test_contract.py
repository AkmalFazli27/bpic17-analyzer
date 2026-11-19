from __future__ import annotations

import inspect

import pytest

from bpic17 import config
from bpic17.analysis.ex_11_15 import run_11_15
from bpic17.analysis.ex_11_18 import run_11_18
from bpic17.analysis.ex_11_22 import run_11_22
from bpic17.analysis.ex_11_7 import run_11_7
from bpic17.analysis.ex_11_7_abc import run_abc
from bpic17.analysis.ex_11_7_de import run_de
from bpic17.core.durations import case_durations, mean_cycle_days
from bpic17.core.filters import get_complete_occurrences
from bpic17.core.filters_contains import filter_contains
from bpic17.core.filters_endpoint import filter_endpoint
from bpic17.core.loader import load_xes, validate_log
from bpic17.core.overview import build_overview
from bpic17.explorer.case_detail import case_memberships, get_case_events, search_cases
from bpic17.export.exporter import export_cases, export_summary
from bpic17.models import AnalysisResult, LogInfo, ValidationReport
from tests.helpers import make_log


def test_analysis_result_fields():
    fields = AnalysisResult.__dataclass_fields__
    for name in [
        "code",
        "title",
        "rule",
        "n_cases",
        "denominator",
        "percentage",
        "mean_cycle_days",
        "case_ids",
        "evidence",
        "notes",
        "details",
    ]:
        assert name in fields


def test_log_info_and_validation_report_fields():
    assert "file_name" in LogInfo.__dataclass_fields__
    assert "n_cases" in LogInfo.__dataclass_fields__
    assert "is_valid" in ValidationReport.__dataclass_fields__
    assert "missing_required" in ValidationReport.__dataclass_fields__


def test_config_constants():
    assert config.CASE_ID == "case:concept:name"
    assert config.ACTIVITY == "concept:name"
    assert config.TIMESTAMP == "time:timestamp"
    assert config.LIFECYCLE == "lifecycle:transition"
    assert config.RESOURCE == "org:resource"
    assert config.ORDER == "_order"
    assert config.ACT_O_ACCEPTED == "O_Accepted"
    assert config.ACT_O_REFUSED == "O_Refused"
    assert config.ACT_O_CANCELLED == "O_Cancelled"
    assert config.LIFECYCLE_COMPLETE == "complete"


def test_public_signatures():
    assert list(inspect.signature(load_xes).parameters) == ["path", "progress_cb"]
    assert list(inspect.signature(validate_log).parameters) == ["df"]
    assert list(inspect.signature(case_durations).parameters) == ["df"]
    assert list(inspect.signature(mean_cycle_days).parameters) == ["df", "case_ids"]
    assert list(inspect.signature(build_overview).parameters) == ["df"]
    assert list(inspect.signature(filter_contains).parameters) == ["df", "activity"]
    assert list(inspect.signature(filter_endpoint).parameters) == ["df", "activity"]
    assert list(inspect.signature(get_complete_occurrences).parameters) == ["df", "activity"]
    assert list(inspect.signature(run_abc).parameters) == ["df"]
    assert list(inspect.signature(run_de).parameters) == ["df"]
    assert list(inspect.signature(run_11_7).parameters) == ["df"]
    assert list(inspect.signature(run_11_15).parameters) == ["df"]
    assert list(inspect.signature(run_11_18).parameters) == ["df"]
    assert list(inspect.signature(run_11_22).parameters) == ["df"]
    assert list(inspect.signature(get_case_events).parameters) == ["df", "case_id"]
    assert list(inspect.signature(search_cases).parameters) == ["case_ids", "query"]
    assert list(inspect.signature(case_memberships).parameters) == ["df", "case_id", "results"]
    assert list(inspect.signature(export_summary).parameters) == ["results", "path"]
    assert list(inspect.signature(export_cases).parameters) == ["result", "path", "include_evidence"]


def test_make_log_schema():
    df = make_log(
        [
            {"case": "C1", "activity": "A", "timestamp": "2020-01-01 00:00:00"},
            {"case": "C1", "activity": "B", "timestamp": "2020-01-02 00:00:00"},
        ]
    )
    for column in [
        "case:concept:name",
        "concept:name",
        "time:timestamp",
        "lifecycle:transition",
        "org:resource",
        "_order",
    ]:
        assert column in df.columns
    assert list(df["_order"]) == [0, 1]


def test_gui_modules_importable():
    pytest.importorskip("PySide6")
    from bpic17.gui.main_window import MainWindow
    from bpic17.gui.workers import AnalysisWorker

    assert MainWindow is not None
    assert AnalysisWorker is not None
