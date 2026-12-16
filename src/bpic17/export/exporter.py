from __future__ import annotations

from pathlib import Path

import pandas as pd

from bpic17 import config
from bpic17.models import AnalysisResult

SUMMARY_COLUMNS = [
    "code",
    "title",
    "rule",
    "n_cases",
    "denominator",
    "percentage",
    "mean_cycle_days",
    "notes",
]

CASE_COLUMNS = [
    "case_id",
    "code",
    "rule",
    "n_cases",
    "denominator",
]


def _ensure_parent(path: str | Path) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)


def _notes_text(notes: list[str] | None) -> str:
    return " | ".join(notes or [])


def export_summary(results: list[AnalysisResult], path: str) -> None:
    """Simpan ringkasan semua ``AnalysisResult`` ke CSV.

    Kolom yang ditulis: code, title, rule, n_cases, denominator, percentage,
    mean_cycle_days, dan notes. File memakai ``utf-8-sig`` agar terbuka benar
    di Excel.
    """
    rows = [
        {
            "code": result.code,
            "title": result.title,
            "rule": result.rule,
            "n_cases": result.n_cases,
            "denominator": result.denominator,
            "percentage": result.percentage,
            "mean_cycle_days": result.mean_cycle_days,
            "notes": _notes_text(result.notes),
        }
        for result in results
    ]
    frame = pd.DataFrame(rows, columns=SUMMARY_COLUMNS)

    _ensure_parent(path)
    frame.to_csv(path, index=False, encoding="utf-8-sig")


def export_event_log_xes(df: pd.DataFrame, path: str | Path) -> Path:
    """Ekspor event log aktif (DataFrame) ke format standar XES (.xes)."""
    if df is None or df.empty:
        raise ValueError("Event log kosong; tidak dapat diekspor ke XES.")

    missing = [col for col in config.REQUIRED_COLUMNS if col not in df.columns]
    if missing:
        raise ValueError(
            "Kolom wajib tidak ditemukan untuk ekspor XES: " + ", ".join(missing)
        )

    target = Path(path)
    if target.exists() and target.is_dir():
        raise IsADirectoryError(f"Tujuan ekspor adalah direktori: {target}")
    if target.suffix.lower() != ".xes":
        target = target.with_suffix(".xes")

    export_df = df.drop(
        columns=[config.ORDER, config.ORIGINAL_TIMESTAMP],
        errors="ignore",
    ).copy()
    export_df[config.CASE_ID] = export_df[config.CASE_ID].astype(str)
    export_df[config.ACTIVITY] = export_df[config.ACTIVITY].astype(str)
    export_df[config.TIMESTAMP] = pd.to_datetime(
        export_df[config.TIMESTAMP], errors="coerce", utc=True
    )

    import pm4py

    event_log = pm4py.convert_to_event_log(
        export_df, case_id_key=config.CASE_ID
    )
    _ensure_parent(target)
    pm4py.write_xes(event_log, str(target), show_progress_bar=False)
    return target


def export_cases(
    result: AnalysisResult,
    path: str,
    include_evidence: bool = False,
) -> None:
    """Simpan daftar case ID terpilih ke CSV.

    Kolom minimal: case_id, code, rule, n_cases, denominator. Jika
    ``include_evidence=True`` dan evidence tersedia, kolom evidence
    (activity, timestamp, lifecycle, resource, position, role) ikut ditulis
    dan digabung berdasarkan ``case_id``.
    """
    frame = pd.DataFrame(
        {"case_id": pd.Series(result.case_ids, dtype="object")}
    )
    frame["code"] = result.code
    frame["rule"] = result.rule
    frame["n_cases"] = result.n_cases
    frame["denominator"] = result.denominator
    frame = frame.loc[:, CASE_COLUMNS]

    if (
        include_evidence
        and result.evidence is not None
        and not result.evidence.empty
        and "case_id" in result.evidence.columns
    ):
        frame = frame.merge(
            result.evidence.copy(),
            on="case_id",
            how="left",
        )

    _ensure_parent(path)
    frame.to_csv(path, index=False, encoding="utf-8-sig")


def export_event_log_xes(df: pd.DataFrame, path: str | Path) -> Path:
    """Ekspor event log aktif (DataFrame) ke format standar XES (.xes)."""
    if df is None or df.empty:
        raise ValueError("Event log kosong; tidak dapat diekspor ke XES.")

    missing = [col for col in config.REQUIRED_COLUMNS if col not in df.columns]
    if missing:
        raise ValueError(
            "Kolom wajib tidak ditemukan untuk ekspor XES: " + ", ".join(missing)
        )

    target = Path(path)
    if target.exists() and target.is_dir():
        raise IsADirectoryError(f"Tujuan ekspor adalah direktori: {target}")
    if target.suffix.lower() != ".xes":
        target = target.with_suffix(".xes")

    export_df = df.drop(
        columns=[config.ORDER, config.ORIGINAL_TIMESTAMP],
        errors="ignore",
    ).copy()
    export_df[config.CASE_ID] = export_df[config.CASE_ID].astype(str)
    export_df[config.ACTIVITY] = export_df[config.ACTIVITY].astype(str)
    export_df[config.TIMESTAMP] = pd.to_datetime(
        export_df[config.TIMESTAMP], errors="coerce", utc=True
    )

    import pm4py

    event_log = pm4py.convert_to_event_log(
        export_df, case_id_key=config.CASE_ID
    )
    _ensure_parent(target)
    pm4py.write_xes(event_log, str(target), show_progress_bar=False)
    return target
