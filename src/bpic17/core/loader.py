from __future__ import annotations

import re
from pathlib import Path
from xml.etree import ElementTree as ET

import pandas as pd

from bpic17.config import (
    ACTIVITY,
    CASE_ID,
    OPTIONAL_COLUMNS,
    ORDER,
    ORIGINAL_TIMESTAMP,
    REQUIRED_COLUMNS,
    TIMESTAMP,
)
from bpic17.core.log_schema import ColumnMapping, ColumnMappingError
from bpic17.models import LogInfo, ValidationReport

_TZ_SUFFIX_RE = re.compile(r"(?:Z|[+-]\d{2}:?\d{2})$")


def _local_tag(tag: str) -> str:
    if "}" in tag:
        return tag.rsplit("}", 1)[-1]
    return tag


def _strip_tz_suffix(raw_value: str) -> str:
    return _TZ_SUFFIX_RE.sub("", raw_value.strip())


def _extract_original_timestamps(
    source: Path, timestamp_key: str
) -> list[str | None] | None:
    """Stream XES events to capture raw timestamp strings without UTC shift."""
    try:
        try:
            from lxml import etree as xml_parser  # type: ignore[import-not-found]
        except ImportError:
            xml_parser = ET

        timestamps: list[str | None] = []
        in_event = False
        current_ts: str | None = None

        for event_kind, elem in xml_parser.iterparse(
            str(source), events=("start", "end")
        ):
            tag = _local_tag(str(elem.tag))
            if event_kind == "start":
                if tag == "event":
                    in_event = True
                    current_ts = None
            else:
                if in_event and tag == "date" and elem.attrib.get("key") == timestamp_key:
                    if current_ts is None:
                        raw_val = elem.attrib.get("value")
                        if raw_val is not None:
                            current_ts = _strip_tz_suffix(str(raw_val))
                elif tag == "event" and in_event:
                    timestamps.append(current_ts)
                    in_event = False
                    current_ts = None
                    elem.clear()
                elif tag == "trace":
                    elem.clear()

        return timestamps
    except Exception:
        return None


def load_xes(path: str, progress_cb=None) -> tuple[pd.DataFrame, LogInfo]:
    """Load XES using the standard XES keys."""
    return load_mapped_xes(path, ColumnMapping(), progress_cb=progress_cb)


def load_mapped_xes(
    path: str, mapping: ColumnMapping, progress_cb=None
) -> tuple[pd.DataFrame, LogInfo]:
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

    try:
        log = pm4py.read_xes(str(source), variant="iterparse", show_progress_bar=False)
        raw = log if isinstance(log, pd.DataFrame) else pm4py.convert_to_dataframe(log)
    except Exception as exc:
        raise ValueError("Isi berkas tidak dapat dibaca sebagai log XES.") from exc
    if raw.empty:
        raise ValueError("Log XES kosong. Berkas harus memuat setidaknya satu event.")

    source_columns = tuple(raw.columns)
    try:
        mapping.validate(raw.columns)
    except ValueError as exc:
        raise ColumnMappingError(str(exc), source_columns, mapping) from exc

    df = raw.copy()
    aliases = {}
    overwritten = [target for target, original in mapping.items() if target != original]
    for target in [*overwritten, ORDER]:
        if target not in raw.columns:
            continue
        # Keep source attributes when a canonical key would otherwise replace them.
        backup = f"source:{target}"
        while backup in df.columns:
            backup = f"source:{backup}"
        df[backup] = raw[target]
        aliases[target] = backup
    for target, original in mapping.items():
        df[target] = raw[original]

    timestamps = df[TIMESTAMP]
    if pd.api.types.is_numeric_dtype(timestamps.dtype):
        timestamps = timestamps.astype("string")
    df[TIMESTAMP] = pd.to_datetime(timestamps, errors="coerce", utc=True, format="mixed")
    report = validate_log(df)
    if not report.is_valid:
        raise ColumnMappingError(" ".join(report.errors), source_columns, mapping)

    df[CASE_ID] = df[CASE_ID].astype("string")
    df[ACTIVITY] = df[ACTIVITY].astype("string")
    original_ts = _extract_original_timestamps(source, mapping.timestamp)
    if (
        original_ts is not None
        and len(original_ts) == len(df)
        and any(val is not None for val in original_ts)
    ):
        df[ORIGINAL_TIMESTAMP] = pd.to_datetime(
            original_ts, errors="coerce", format="mixed"
        )
    df[ORDER] = range(len(df))
    df = df.sort_values([CASE_ID, TIMESTAMP, ORDER], kind="stable").reset_index(drop=True)
    df.attrs["column_mapping"] = mapping
    df.attrs["source_attribute_aliases"] = aliases
    info = LogInfo(
        file_name=source.name,
        status="valid",
        n_cases=int(df[CASE_ID].nunique(dropna=True)),
        n_events=len(df),
        attributes=list(source_columns),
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

    for column in (CASE_ID, ACTIVITY):
        if column in df.columns:
            values = df[column].astype("string")
            empty_count = int((values.isna() | values.str.strip().eq("")).sum())
            if empty_count:
                errors.append(f"Terdapat {empty_count} nilai kosong pada {column}.")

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
