from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

import pandas as pd

if TYPE_CHECKING:
    from pm4py.objects.log.obj import EventLog
    from pm4py.objects.petri_net.obj import Marking, PetriNet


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


@dataclass
class PreparedLog:
    """Event log PM4Py yang sudah dikonversi sekali beserta signature datanya."""

    log: EventLog
    signature: str
    n_cases: int
    n_events: int
    warnings: list[str] = field(default_factory=list)


@dataclass
class ModelResult:
    """Hasil discovery satu algoritma pada satu PreparedLog."""

    algorithm: str
    params: dict
    net: PetriNet
    im: Marking
    fm: Marking
    n_cases: int
    n_events: int
    discovery_seconds: float
    pm4py_version: str
    data_signature: str


@dataclass
class MetricValue:
    """Satu nilai metrik kualitas; None berarti N/A beserta alasannya."""

    value: float | bool | None
    status: str
    reason: str | None = None
    seconds: float | None = None

    def __post_init__(self) -> None:
        if self.status not in {"ok", "na"}:
            raise ValueError("status MetricValue harus 'ok' atau 'na'.")
        if self.status == "na" and not (self.reason or "").strip():
            raise ValueError("MetricValue berstatus 'na' wajib punya reason.")

    @classmethod
    def ok(
        cls,
        value: float | bool,
        seconds: float | None = None,
    ) -> MetricValue:
        return cls(value=value, status="ok", reason=None, seconds=seconds)

    @classmethod
    def na(cls, reason: str, seconds: float | None = None) -> MetricValue:
        return cls(value=None, status="na", reason=reason, seconds=seconds)


@dataclass
class QualityReport:
    """Soundness dan empat metrik kualitas untuk satu model."""

    soundness: MetricValue
    fitness: MetricValue
    precision: MetricValue
    generalization: MetricValue
    simplicity: MetricValue
    diagnostics: dict | None = None
