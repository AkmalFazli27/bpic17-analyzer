"""Analisis event log BPIC17 untuk Exercise 11.7 A, B, C (Anggota 2).

Script ini adalah artefak validasi A2, bukan modul ekspor produksi A3 dan bukan
pengganti GUI. Alur:

1. Baca XES dengan ``load_xes`` A1 bila sudah tersedia; jika masih stub,
   fallback ke PM4Py dan normalisasi ke kontrak DataFrame A1.
2. Periksa atribut wajib/opsional dan ringkasan log.
3. Jalankan ``filter_contains`` dan ``run_abc``.
4. Simpan case ID, evidence, ringkasan hasil, dan laporan atribut ke
   ``exports/a2_ex117_abc/`` (folder ini di-gitignore).

Angka referensi tidak ditulis di script ini. Perbandingan dengan acuan hanya
dilakukan di dokumentasi.
"""

from __future__ import annotations

import argparse
import json
import platform
import sys
from pathlib import Path
from typing import Any

import pandas as pd

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from bpic17 import config  # noqa: E402
from bpic17.analysis import ex_11_7_abc  # noqa: E402
from bpic17.analysis.ex_11_7_abc import run_abc  # noqa: E402
from bpic17.core.durations import mean_cycle_days  # noqa: E402
from bpic17.core.filters_contains import filter_contains  # noqa: E402
from bpic17.core.loader import load_xes  # noqa: E402
from bpic17.models import AnalysisResult  # noqa: E402

DEFAULT_DATASETS = [
    REPO / "datasets" / "BPI Challenge 2017.xes.gz",
    REPO / "data" / "BPIC17.xes",
]
DEFAULT_OUTPUT_DIR = REPO / "exports" / "a2_ex117_abc"


def _fallback_mean_cycle_days(
    df: pd.DataFrame,
    case_ids: list[str] | None = None,
) -> float | None:
    """Implementasi sementara kontrak A1 selama ``mean_cycle_days`` stub.

    Kode produksi tetap memanggil helper A1; fungsi ini hanya dipakai script
    validasi dan tidak disalin ke modul produksi.
    """
    if df.empty:
        return None
    if case_ids is None:
        case_ids = df[config.CASE_ID].dropna().unique().tolist()
    elif len(case_ids) == 0:
        return None

    selected = df[df[config.CASE_ID].isin(case_ids)]
    if selected.empty:
        return None

    grouped = selected.groupby(config.CASE_ID)[config.TIMESTAMP].agg(
        ["min", "max"]
    )
    durations = (
        grouped["max"] - grouped["min"]
    ).dt.total_seconds() / 86400.0
    return float(durations.mean())


def _load_with_pm4py(path: Path) -> pd.DataFrame:
    try:
        import pm4py
    except ImportError as exc:
        raise SystemExit(
            "PM4Py belum terpasang. Jalankan: pip install -r requirements.txt"
        ) from exc

    log = pm4py.read_xes(str(path))
    if isinstance(log, pd.DataFrame):
        return log.copy()
    return pm4py.convert_to_dataframe(log)


def _normalize_contract(
    df: pd.DataFrame,
) -> tuple[pd.DataFrame, bool]:
    """Terapkan kontrak DataFrame A1: kolom wajib, ``_order``, timestamp, urutan."""
    missing = [
        column for column in config.REQUIRED_COLUMNS if column not in df.columns
    ]
    if missing:
        raise ValueError(
            "Kolom wajib tidak ditemukan: " + ", ".join(missing)
        )

    work = df.copy()
    order_added = config.ORDER not in work.columns
    if order_added:
        work[config.ORDER] = range(len(work))

    work[config.TIMESTAMP] = pd.to_datetime(
        work[config.TIMESTAMP],
        utc=True,
        errors="coerce",
    )
    invalid_timestamps = int(work[config.TIMESTAMP].isna().sum())
    if invalid_timestamps:
        raise ValueError(
            f"Ada {invalid_timestamps:,} timestamp yang tidak dapat dibaca."
        )

    work = work.sort_values(
        [config.CASE_ID, config.TIMESTAMP, config.ORDER],
        kind="mergesort",
    ).reset_index(drop=True)
    return work, order_added


def _resolve_duration_helper(df: pd.DataFrame) -> str:
    """Pakai helper A1 bila sudah ada; pasang fallback validasi bila masih stub."""
    try:
        mean_cycle_days(df)
    except NotImplementedError:
        ex_11_7_abc.mean_cycle_days = _fallback_mean_cycle_days
        return "fallback sementara (mean_cycle_days A1 masih stub)"
    return "mean_cycle_days A1"


def _to_native(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(key): _to_native(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_to_native(item) for item in value]
    if hasattr(value, "item"):
        return value.item()
    return value


def _attribute_report(
    df: pd.DataFrame,
    dataset: Path,
    loader: str,
    duration_helper: str,
    order_added: bool,
) -> dict[str, Any]:
    report: dict[str, Any] = {
        "dataset": str(dataset),
        "dataset_size_bytes": dataset.stat().st_size,
        "loader": loader,
        "duration_helper": duration_helper,
        "order_added": order_added,
        "n_events": int(len(df)),
        "n_cases": int(df[config.CASE_ID].nunique()),
        "n_activities": int(df[config.ACTIVITY].nunique()),
        "required_columns": {
            column: column in df.columns for column in config.REQUIRED_COLUMNS
        },
        "optional_columns": {
            column: column in df.columns for column in config.OPTIONAL_COLUMNS
        },
        "columns": list(df.columns),
        "dtypes": {column: str(dtype) for column, dtype in df.dtypes.items()},
        "missing_values": {
            column: int(count) for column, count in df.isna().sum().items()
        },
        "timestamp_min": str(df[config.TIMESTAMP].min()),
        "timestamp_max": str(df[config.TIMESTAMP].max()),
        "top_activities": _to_native(
            df[config.ACTIVITY].value_counts().head(10).to_dict()
        ),
        "python_version": platform.python_version(),
        "pandas_version": pd.__version__,
    }

    if config.LIFECYCLE in df.columns:
        report["lifecycle_counts"] = _to_native(
            df[config.LIFECYCLE].value_counts(dropna=False).to_dict()
        )
    if config.RESOURCE in df.columns:
        report["top_resources"] = _to_native(
            df[config.RESOURCE].value_counts(dropna=False).head(10).to_dict()
        )

    try:
        import pm4py

        report["pm4py_version"] = pm4py.__version__
    except ImportError:
        report["pm4py_version"] = None

    return report


def _result_prefix(result: AnalysisResult) -> str:
    return result.code.lower().replace(".", "_").replace("-", "_")


def _save_result(result: AnalysisResult, output_dir: Path) -> list[Path]:
    prefix = _result_prefix(result)
    written: list[Path] = []

    case_ids_path = output_dir / f"{prefix}_case_ids.csv"
    pd.DataFrame({"case_id": result.case_ids}).to_csv(
        case_ids_path,
        index=False,
        encoding="utf-8-sig",
    )
    written.append(case_ids_path)

    if result.evidence is not None:
        evidence_path = output_dir / f"{prefix}_evidence.csv"
        result.evidence.to_csv(
            evidence_path,
            index=False,
            encoding="utf-8-sig",
        )
        written.append(evidence_path)

    return written


def _summary_row(result: AnalysisResult) -> dict[str, Any]:
    return {
        "code": result.code,
        "title": result.title,
        "rule": result.rule,
        "n_cases": result.n_cases,
        "denominator": result.denominator,
        "percentage": result.percentage,
        "mean_cycle_days": result.mean_cycle_days,
        "n_case_ids": len(result.case_ids),
        "n_evidence": (
            None if result.evidence is None else len(result.evidence)
        ),
        "notes": " | ".join(result.notes),
        "details": json.dumps(
            _to_native(result.details),
            ensure_ascii=False,
        ),
    }


def _resolve_dataset(path: Path | None) -> Path:
    if path is not None:
        if not path.exists():
            raise SystemExit(f"Dataset tidak ditemukan: {path}")
        return path

    for candidate in DEFAULT_DATASETS:
        if candidate.exists():
            return candidate

    raise SystemExit(
        "Dataset tidak ditemukan. Letakkan di salah satu path berikut:\n"
        + "\n".join(f"- {candidate}" for candidate in DEFAULT_DATASETS)
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Analisis 11.7 A, B, C BPIC17 (Anggota 2)",
    )
    parser.add_argument(
        "--dataset",
        type=Path,
        default=None,
        help="Path file XES/XES.gz BPIC17.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help="Folder artefak validasi A2.",
    )
    args = parser.parse_args(argv)

    dataset = _resolve_dataset(args.dataset)
    output_dir = args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)

    loader = "load_xes A1"
    try:
        df, _ = load_xes(str(dataset))
    except NotImplementedError:
        loader = "fallback PM4Py (load_xes A1 masih stub)"
        print(
            "Catatan: load_xes A1 belum tersedia; memakai PM4Py langsung.",
            flush=True,
        )
        df = _load_with_pm4py(dataset)

    df, order_added = _normalize_contract(df)
    duration_helper = _resolve_duration_helper(df)

    accepted_ids = filter_contains(df, config.ACT_O_ACCEPTED)
    results = run_abc(df)

    report = _attribute_report(
        df,
        dataset,
        loader,
        duration_helper,
        order_added,
    )
    report["filter_contains_o_accepted"] = len(accepted_ids)
    report["results"] = [_summary_row(result) for result in results]

    report_path = output_dir / "attribute_report.json"
    report_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    summary_path = output_dir / "summary.csv"
    pd.DataFrame([_summary_row(result) for result in results]).to_csv(
        summary_path,
        index=False,
        encoding="utf-8-sig",
    )

    written = [report_path, summary_path]
    for result in results:
        written.extend(_save_result(result, output_dir))

    print(f"Dataset        : {dataset}")
    print(f"Loader         : {loader}")
    print(f"Duration helper: {duration_helper}")
    print(f"Events         : {len(df):,}")
    print(f"Cases          : {df[config.CASE_ID].nunique():,}")
    print(f"O_Accepted     : {len(accepted_ids):,} case")
    for result in results:
        evidence_rows = (
            None if result.evidence is None else len(result.evidence)
        )
        print(
            f"{result.code}: n_cases={result.n_cases:,} "
            f"denominator={result.denominator:,} "
            f"percentage={result.percentage} "
            f"mean_cycle_days={result.mean_cycle_days} "
            f"case_ids={len(result.case_ids):,} "
            f"evidence={evidence_rows}"
        )

    print("Artefak:")
    for path in written:
        print(f"- {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
