"""Tes integrasi end-to-end penuh pada dataset Sepsis Cases (Anggota 5).

Bertanda `@pytest.mark.slow`. Otomatis dilewati bila berkas Sepsis `.xes` atau
`.xes.gz` belum diletakkan di folder `datasets/` atau `data/`.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest

from bpic17.gui.dataset_io import load_dataset_file
from bpic17.gui.panels.discovery_panel import (
    ExecutionRecord,
    export_execution_records_csv,
    export_execution_records_json,
)
from bpic17.mining.discovery import run_alpha, run_inductive
from bpic17.mining.preprocess import prepare_log
from bpic17.mining.quality import evaluate_quality

REPO = Path(__file__).resolve().parents[1]
SEPSIS_CANDIDATES = [
    REPO / "datasets" / "Sepsis Cases - Event Log.xes.gz",
    REPO / "datasets" / "Sepsis Cases - Event Log.xes",
    REPO / "data" / "Sepsis Cases - Event Log.xes.gz",
    REPO / "data" / "Sepsis Cases - Event Log.xes",
    REPO / "data" / "Sepsis.xes.gz",
    REPO / "data" / "Sepsis.xes",
]

pytestmark = pytest.mark.slow


def _sepsis_path() -> Path:
    for candidate in SEPSIS_CANDIDATES:
        if candidate.is_file():
            return candidate
    pytest.skip(
        "Dataset Sepsis belum tersedia; letakkan di salah satu lokasi: "
        + ", ".join(str(p) for p in SEPSIS_CANDIDATES)
    )


def test_sepsis_full_pipeline_alpha_inductive_quality_and_export(tmp_path):
    path = _sepsis_path()
    df, info = load_dataset_file(path)
    assert info.n_cases == 1050
    assert info.n_events == 15214

    prepared = prepare_log(df)
    assert prepared.n_cases == info.n_cases
    assert prepared.n_events == info.n_events

    alpha_model = run_alpha(prepared)
    alpha_report = evaluate_quality(prepared, alpha_model)

    inductive_model = run_inductive(prepared, noise_threshold=0.0)
    inductive_report = evaluate_quality(prepared, inductive_model)

    assert alpha_model.data_signature == inductive_model.data_signature == prepared.signature
    assert inductive_report.soundness.status == "ok"
    assert inductive_report.soundness.value is True

    for report in (alpha_report, inductive_report):
        for name in ("soundness", "fitness", "precision", "generalization", "simplicity"):
            metric = getattr(report, name)
            assert metric.status in {"ok", "na"}
            if metric.status == "na":
                assert metric.value is None
                assert metric.reason

    records = [
        ExecutionRecord.from_run(
            run_id=1,
            dataset=info.file_name,
            column_mapping={
                "case_id": "case:concept:name",
                "activity": "concept:name",
                "timestamp": "time:timestamp",
            },
            is_filtered=False,
            active_filters=[],
            prepared=prepared,
            model=alpha_model,
            report=alpha_report,
        ),
        ExecutionRecord.from_run(
            run_id=2,
            dataset=info.file_name,
            column_mapping={
                "case_id": "case:concept:name",
                "activity": "concept:name",
                "timestamp": "time:timestamp",
            },
            is_filtered=False,
            active_filters=[],
            prepared=prepared,
            model=inductive_model,
            report=inductive_report,
        ),
    ]

    json_file = export_execution_records_json(records, tmp_path / "sepsis_runs.json")
    csv_file = export_execution_records_csv(records, tmp_path / "sepsis_runs.csv")

    parsed = json.loads(json_file.read_text(encoding="utf-8"))
    assert parsed["record_count"] == 2
    with csv_file.open("r", encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 2
    assert rows[0]["algorithm"] == "alpha"
    assert rows[1]["algorithm"] == "inductive"
