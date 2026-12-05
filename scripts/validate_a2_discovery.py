"""Reproduksi validasi discovery A2 (F09) pada log Sepsis.

Alur yang dijalankan sama dengan alur aplikasi: impor XES lewat
``load_dataset_file``, konversi sekali lewat ``prepare_log``, lalu Alpha dan
Inductive Miner. Skrip mencetak angka yang dipakai di laporan dan membuktikan
model lama tidak cocok setelah filter berubah.

Pemakaian:
    .venv\\Scripts\\python.exe scripts/validate_a2_discovery.py [path.xes.gz]
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))
if str(REPO / "src") not in sys.path:
    sys.path.insert(0, str(REPO / "src"))

from bpic17.filters.attribute_filter import AttributeFilter  # noqa: E402
from bpic17.filters.engine import FilterEngine  # noqa: E402
from bpic17.gui.dataset_io import load_dataset_file  # noqa: E402
from bpic17.mining.discovery import (  # noqa: E402
    format_marking,
    model_structure_counts,
    run_alpha,
    run_inductive,
)
from bpic17.mining.preprocess import prepare_log  # noqa: E402

DATASET_CANDIDATES = [
    REPO / "datasets" / "Sepsis Cases - Event Log.xes.gz",
    REPO / "data" / "Sepsis Cases - Event Log.xes.gz",
    REPO / "data" / "Sepsis.xes.gz",
]


def _dataset_path(argv: list[str]) -> Path | None:
    if len(argv) > 1:
        candidate = Path(argv[1])
        return candidate if candidate.exists() else None
    for candidate in DATASET_CANDIDATES:
        if candidate.exists():
            return candidate
    return None


def _print_model(label: str, result) -> None:
    counts = model_structure_counts(result)
    print(f"\n[{label}]")
    print(f"  parameter        : {result.params or 'default'}")
    print(f"  place            : {counts['places']}")
    print(f"  transition       : {counts['transitions']}")
    print(f"  arc              : {counts['arcs']}")
    print(f"  initial marking  : {format_marking(result.im)}")
    print(f"  final marking    : {format_marking(result.fm)}")
    print(f"  discovery seconds: {result.discovery_seconds:.4f}")
    print(f"  PM4Py version    : {result.pm4py_version}")
    print(f"  data signature   : {result.data_signature}")


def main(argv: list[str]) -> int:
    path = _dataset_path(argv)
    if path is None:
        print(
            "Dataset Sepsis tidak ditemukan. Letakkan di salah satu lokasi:\n  "
            + "\n  ".join(str(candidate) for candidate in DATASET_CANDIDATES)
        )
        return 1

    print(f"Dataset: {path}")
    df, info = load_dataset_file(path)
    print(f"Case    : {info.n_cases}")
    print(f"Event   : {info.n_events}")
    print(f"Kolom   : {len(info.attributes)} atribut")

    prepared = prepare_log(df)
    print(f"Signature awal   : {prepared.signature}")
    if prepared.warnings:
        for warning in prepared.warnings:
            print(f"Warning          : {warning}")

    alpha = run_alpha(prepared)
    inductive = run_inductive(prepared, noise_threshold=0.0)
    _print_model("Alpha Miner (default)", alpha)
    _print_model("Inductive Miner (noise_threshold=0.0)", inductive)

    # Filter yang menyisakan sebagian log: bukti signature ikut berubah.
    activity_column = "concept:name"
    activities = sorted(df[activity_column].dropna().unique())
    sample_activity = activities[0] if activities else None
    engine = FilterEngine(
        [AttributeFilter(activity_column, "equals", sample_activity)]
    )
    filtered = engine.apply(df)
    filtered_prepared = prepare_log(filtered.filtered_df)
    print("\n[Bukti signature berubah setelah filter]")
    print(f"  filter activity  : {sample_activity!r}")
    print(f"  case/event baru  : {filtered_prepared.n_cases}/{filtered_prepared.n_events}")
    print(f"  signature baru   : {filtered_prepared.signature}")
    print(f"  signature berbeda: {filtered_prepared.signature != prepared.signature}")
    print(
        "  model lama cocok : "
        f"{alpha.data_signature == filtered_prepared.signature}"
    )

    # Filter yang menghabiskan log harus gagal informatif, bukan crash diam.
    empty_engine = FilterEngine(
        [AttributeFilter(activity_column, "equals", "__tidak_ada__")]
    )
    empty_prepared = empty_engine.apply(df)
    try:
        prepare_log(empty_prepared.filtered_df)
    except ValueError as exc:
        print(f"  log kosong       : ValueError({exc})")
    else:
        print("  log kosong       : TIDAK menghasilkan error (salah)")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
