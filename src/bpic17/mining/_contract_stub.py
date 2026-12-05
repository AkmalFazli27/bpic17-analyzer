"""Sementara: salinan kontrak milik Anggota 2.

Anggota 2 akan menaruh dataclass ini di ``bpic17.models``. Selama belum
tersedia, modul ini menjadi sumber tunggal agar kode quality dapat memakai
bentuk kontrak yang sama tanpa menyentuh ``models.py``.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class PreparedLog:
    log: Any
    signature: str
    n_cases: int
    n_events: int
    warnings: list[str] = field(default_factory=list)


@dataclass
class ModelResult:
    algorithm: str
    params: dict
    net: Any
    im: Any
    fm: Any
    n_cases: int
    n_events: int
    discovery_seconds: float
    pm4py_version: str
    data_signature: str


@dataclass
class MetricValue:
    value: float | bool | None
    status: str
    reason: str | None = None
    seconds: float | None = None


@dataclass
class QualityReport:
    soundness: MetricValue
    fitness: MetricValue
    precision: MetricValue
    generalization: MetricValue
    simplicity: MetricValue
    diagnostics: dict | None = None
