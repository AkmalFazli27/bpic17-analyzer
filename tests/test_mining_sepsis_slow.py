"""Validasi discovery pada log Sepsis penuh.

Tes ini memakai jalur impor GUI (``load_dataset_file``) sehingga yang diuji
adalah alur nyata: berkas ``.xes.gz`` -> DataFrame kontrak -> PreparedLog ->
Alpha/Inductive. Dataset dilewati bila tidak tersedia di mesin.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from bpic17.gui.dataset_io import load_dataset_file
from bpic17.mining.discovery import (
    format_marking,
    model_structure_counts,
    run_alpha,
    run_inductive,
)
from bpic17.mining.preprocess import prepare_log

REPO = Path(__file__).resolve().parents[1]
DATASET_CANDIDATES = [
    REPO / "datasets" / "Sepsis Cases - Event Log.xes.gz",
    REPO / "data" / "Sepsis Cases - Event Log.xes.gz",
    REPO / "data" / "Sepsis.xes.gz",
]

EXPECTED_CASES = 1050
EXPECTED_EVENTS = 15214

pytestmark = pytest.mark.slow


def _dataset_path() -> Path:
    for candidate in DATASET_CANDIDATES:
        if candidate.exists():
            return candidate
    pytest.skip(
        "Dataset Sepsis tidak tersedia; letakkan di "
        + " atau ".join(str(path) for path in DATASET_CANDIDATES)
    )


@pytest.fixture(scope="module")
def sepsis_prepared():
    path = _dataset_path()
    df, info = load_dataset_file(path)

    assert info.n_cases == EXPECTED_CASES
    assert info.n_events == EXPECTED_EVENTS

    return prepare_log(df)


def test_sepsis_prepared_counts_and_warnings(sepsis_prepared):
    assert sepsis_prepared.n_cases == EXPECTED_CASES
    assert sepsis_prepared.n_events == EXPECTED_EVENTS
    assert len(sepsis_prepared.log) == EXPECTED_CASES
    # Sepsis hanya memakai lifecycle "complete".
    assert sepsis_prepared.warnings == []


def test_sepsis_alpha_produces_petri_net(sepsis_prepared):
    result = run_alpha(sepsis_prepared)

    counts = model_structure_counts(result)
    assert counts["places"] > 0
    assert counts["transitions"] > 0
    assert counts["arcs"] > 0
    assert result.im and result.fm
    assert format_marking(result.im) != "kosong"
    assert result.data_signature == sepsis_prepared.signature
    assert result.discovery_seconds > 0


def test_sepsis_inductive_produces_petri_net(sepsis_prepared):
    result = run_inductive(sepsis_prepared, noise_threshold=0.0)

    counts = model_structure_counts(result)
    assert counts["places"] > 0
    assert counts["transitions"] > 0
    assert counts["arcs"] > 0
    assert result.im and result.fm
    assert result.params == {"noise_threshold": 0.0}
    assert result.data_signature == sepsis_prepared.signature


def test_sepsis_both_miners_share_same_log_signature(sepsis_prepared):
    alpha = run_alpha(sepsis_prepared)
    inductive = run_inductive(sepsis_prepared, noise_threshold=0.0)

    assert alpha.data_signature == inductive.data_signature
    assert alpha.n_cases == inductive.n_cases == EXPECTED_CASES
    assert alpha.n_events == inductive.n_events == EXPECTED_EVENTS
