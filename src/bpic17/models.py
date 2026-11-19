from dataclasses import dataclass, field
from typing import Any

import pandas as pd


@dataclass
class AnalysisResult:
    code: str
    title: str
    rule: str
    n_cases: int
    denominator: int
    percentage: float | None
    mean_cycle_days: float | None
    case_ids: list[str]
    evidence: pd.DataFrame | None = None
    notes: list[str] = field(default_factory=list)
    details: dict[str, Any] = field(default_factory=dict)


@dataclass
class LogInfo:
    file_name: str
    status: str
    n_cases: int
    n_events: int
    attributes: list[str]


@dataclass
class ValidationReport:
    is_valid: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    missing_required: list[str] = field(default_factory=list)
    missing_optional: list[str] = field(default_factory=list)


@dataclass
class OverviewStats:
    n_cases: int
    n_events: int
    activity_counts: pd.Series
    start_time: pd.Timestamp | None
    end_time: pd.Timestamp | None
    mean_cycle_days: float | None
    case_durations: pd.DataFrame
