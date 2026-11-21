from __future__ import annotations

from pathlib import Path

import pandas as pd

from bpic17.config import CASE_ID, OPTIONAL_COLUMNS, ORDER, REQUIRED_COLUMNS, TIMESTAMP
from bpic17.models import LogInfo, ValidationReport


def load_xes(path: str, progress_cb=None) -> tuple[pd.DataFrame, LogInfo]:
    """Read an XES file into the project's stable, tabular log contract.

    ``_order`` is assigned before sorting so events with equal timestamps keep
    the order in which they occurred in the source log.
    """
    source = Path(path)
    if source.suffix.lower() != ".xes":
        raise ValueError("File harus berformat XES (.xes).")
    if not source.is_file():
        raise FileNotFoundError(f"File XES tidak ditemukan: {source}")

    if progress_cb is not None:
        progress_cb(0)

    try:
        import pm4py
    except ImportError as exc:  # pragma: no cover - depends on local install
        raise ImportError(
            "PM4Py belum terpasang. Jalankan: pip install -r requirements.txt"
        ) from exc

    log = pm4py.read_xes(str(source))
    if isinstance(log, pd.DataFrame):
        df = log.copy()
    else:
        df = pm4py.convert_to_dataframe(log)

    df[ORDER] = range(len(df))
    if TIMESTAMP in df.columns:
        df[TIMESTAMP] = pd.to_datetime(
            df[TIMESTAMP], errors="coerce", utc=True, format="mixed"
        )

    report = validate_log(df)
    if not report.is_valid:
        raise ValueError("Log XES tidak valid: " + "; ".join(report.errors))

    df = df.sort_values([CASE_ID, TIMESTAMP, ORDER], kind="stable").reset_index(drop=True)
    info = LogInfo(
        file_name=source.name,
        status="valid",
        n_cases=int(df[CASE_ID].nunique(dropna=True)),
        n_events=len(df),
        attributes=list(df.columns),
    )
    if progress_cb is not None:
        progress_cb(100)
    return df, info


def validate_log(df: pd.DataFrame) -> ValidationReport:
    """Validate the required event-log columns without mutating ``df``."""
    if not isinstance(df, pd.DataFrame):
        raise TypeError("Log harus berupa pandas DataFrame.")

    missing_required = [column for column in REQUIRED_COLUMNS if column not in df.columns]
    missing_optional = [column for column in OPTIONAL_COLUMNS if column not in df.columns]
    errors = [f"Kolom wajib tidak ditemukan: {column}" for column in missing_required]
    warnings = [
        f"Kolom opsional tidak ditemukan: {column}" for column in missing_optional
    ]

    if TIMESTAMP in df.columns:
        timestamps = pd.to_datetime(
            df[TIMESTAMP], errors="coerce", utc=True, format="mixed"
        )
        invalid_count = int(timestamps.isna().sum())
        if invalid_count:
            errors.append(f"Terdapat {invalid_count} timestamp yang tidak dapat dibaca.")

    return ValidationReport(
        is_valid=not errors,
        errors=errors,
        warnings=warnings,
        missing_required=missing_required,
        missing_optional=missing_optional,
    )
