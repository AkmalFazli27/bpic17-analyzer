"""Konversi sekali DataFrame aktif menjadi ``EventLog`` PM4Py.

Modul ini adalah pintu masuk preprocessing untuk Alpha Miner dan Inductive
Miner. Kedua miner menerima objek ``EventLog`` yang sama persis dari
``prepare_log`` sehingga preprocessing dijamin identik. Modul tidak
mengimpor PySide6 dan dapat diuji tanpa GUI.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

import pandas as pd
import pm4py

from bpic17 import config
from bpic17.models import PreparedLog

_MAPPING_ROLES = ("case_id", "activity", "timestamp")

DEFAULT_MAPPING: dict[str, str] = {
    "case_id": config.CASE_ID,
    "activity": config.ACTIVITY,
    "timestamp": config.TIMESTAMP,
}


@dataclass(frozen=True)
class _ResolvedColumns:
    case_id: str
    activity: str
    timestamp: str

    def as_dict(self) -> dict[str, str]:
        return {
            "case_id": self.case_id,
            "activity": self.activity,
            "timestamp": self.timestamp,
        }


def normalize_mapping(mapping: Any) -> dict[str, str]:
    """Normalisasi pemetaan kolom menjadi tiga nama kolom kanonik.

    ``mapping`` boleh ``None``, mapping dengan sebagian/semua kunci
    ``case_id``/``activity``/``timestamp``, atau objek dengan atribut bernama
    sama (mis. ``ColumnMapping`` milik Anggota 1). Nilai ``None`` jatuh ke
    default di ``config.py``.
    """
    resolved = dict(DEFAULT_MAPPING)
    if mapping is None:
        return resolved

    if isinstance(mapping, Mapping):
        items = list(mapping.items())
    else:
        items = []
        for role in _MAPPING_ROLES:
            if hasattr(mapping, role):
                items.append((role, getattr(mapping, role)))
        if not items:
            raise ValueError(
                "Pemetaan kolom harus dict atau objek dengan atribut "
                "case_id, activity, dan timestamp."
            )

    for key, value in items:
        if key not in _MAPPING_ROLES:
            raise ValueError(
                f"Kunci pemetaan tidak dikenal: {key!r}. "
                f"Gunakan salah satu dari {', '.join(_MAPPING_ROLES)}."
            )
        if value is None:
            continue
        if not isinstance(value, str) or not value.strip():
            raise ValueError(
                f"Nama kolom untuk {key!r} harus string tidak kosong."
            )
        resolved[key] = value.strip()

    if len(set(resolved.values())) != len(resolved):
        raise ValueError(
            "Case ID, activity, dan timestamp tidak boleh memakai kolom "
            f"yang sama: {resolved}."
        )
    return resolved


def _resolve_columns(mapping: Any) -> _ResolvedColumns:
    normalized = normalize_mapping(mapping)
    return _ResolvedColumns(
        case_id=normalized["case_id"],
        activity=normalized["activity"],
        timestamp=normalized["timestamp"],
    )


def _validate_and_normalize(
    df: Any,
    columns: _ResolvedColumns,
) -> pd.DataFrame:
    if not isinstance(df, pd.DataFrame):
        raise TypeError("Log harus berupa pandas DataFrame.")

    role_to_column = columns.as_dict()
    missing = [
        (role, column)
        for role, column in role_to_column.items()
        if column not in df.columns
    ]
    if missing:
        detail = "; ".join(
            f"{role} -> {column!r}" for role, column in missing
        )
        raise ValueError(f"Kolom wajib tidak ditemukan pada log: {detail}.")

    if df.empty:
        raise ValueError(
            "Log kosong: tidak ada event yang bisa diproses untuk discovery."
        )

    working = df.copy()
    if config.ORDER not in working.columns:
        working[config.ORDER] = range(len(working))
    else:
        working[config.ORDER] = working[config.ORDER].fillna(
            pd.Series(range(len(working)), index=working.index)
        )

    original_timestamp_dtype = working[columns.timestamp].dtype
    if pd.api.types.is_numeric_dtype(original_timestamp_dtype):
        raise ValueError(
            "Kolom timestamp "
            f"({columns.timestamp!r}) berisi angka mentah. Nilai numerik "
            "dibaca sebagai epoch nanodetik dan menghasilkan tanggal yang "
            "menyesatkan; gunakan kolom waktu bertipe datetime atau teks "
            "tanggal."
        )
    working[columns.timestamp] = pd.to_datetime(
        working[columns.timestamp],
        errors="coerce",
        utc=True,
        format="mixed",
    )
    invalid_timestamps = int(working[columns.timestamp].isna().sum())
    if invalid_timestamps:
        raise ValueError(
            f"Terdapat {invalid_timestamps} timestamp yang tidak dapat "
            "dibaca pada kolom "
            f"{columns.timestamp!r}."
        )

    null_cases = int(working[columns.case_id].isna().sum())
    if null_cases:
        raise ValueError(
            f"Terdapat {null_cases} event tanpa Case ID pada kolom "
            f"{columns.case_id!r}."
        )

    null_activities = int(working[columns.activity].isna().sum())
    if null_activities:
        raise ValueError(
            f"Terdapat {null_activities} event tanpa activity pada kolom "
            f"{columns.activity!r}."
        )

    _require_text_column(working, columns.case_id, "Case ID")
    _require_text_column(working, columns.activity, "activity")

    working = working.sort_values(
        [columns.case_id, columns.timestamp, config.ORDER],
        kind="stable",
    ).reset_index(drop=True)
    return working


def _require_text_column(
    working: pd.DataFrame,
    column: str,
    label: str,
) -> None:
    """Tolak kolom case/activity non-teks sebelum PM4Py melempar error mentah."""
    dtype = working[column].dtype
    if pd.api.types.is_string_dtype(dtype) or dtype == object:
        return
    raise ValueError(
        f"Kolom {label} ({column!r}) harus berisi teks/string, bukan "
        f"tipe {dtype}."
    )


def _lifecycle_warnings(working: pd.DataFrame) -> list[str]:
    if config.LIFECYCLE not in working.columns:
        return []
    values = (
        working[config.LIFECYCLE]
        .dropna()
        .astype("string")
        .str.strip()
        .dropna()
    )
    unique = sorted(value for value in values.unique() if value)
    if len(unique) <= 1:
        return []
    return [
        "Kolom lifecycle:transition memiliki lebih dari satu nilai "
        f"({', '.join(unique)}). Setiap nilai diperlakukan sebagai event "
        "terpisah kecuali difilter lebih dahulu, sehingga model dapat "
        "memuat langkah ganda."
    ]


def _data_signature(
    working: pd.DataFrame,
    columns: _ResolvedColumns,
    n_cases: int,
    n_events: int,
) -> str:
    digest = hashlib.sha256()
    mapping_payload = json.dumps(
        columns.as_dict(),
        sort_keys=True,
        ensure_ascii=False,
    )
    digest.update(mapping_payload.encode("utf-8"))
    digest.update(f"{n_cases}:{n_events}".encode("utf-8"))

    canonical = working[[columns.case_id, columns.activity, columns.timestamp]]
    hashes = pd.util.hash_pandas_object(canonical, index=False)
    digest.update(hashes.to_numpy(dtype="uint64").tobytes())
    return digest.hexdigest()


def prepare_log(df: Any, mapping: Any = None) -> PreparedLog:
    """Konversi DataFrame aktif menjadi ``PreparedLog`` sekali.

    Urutan event mengikuti ``case_id -> timestamp -> _order`` dari kontrak
    Tahap 1. Signature mencakup pemetaan kolom, jumlah case/event, dan isi
    kolom case/activity/timestamp sehingga hasil model dapat dibuang saat
    data aktif berubah (mis. setelah filter).
    """
    columns = _resolve_columns(mapping)
    working = _validate_and_normalize(df, columns)
    warnings = _lifecycle_warnings(working)

    canonical = working[
        [columns.case_id, columns.activity, columns.timestamp]
    ].rename(
        columns={
            columns.case_id: config.CASE_ID,
            columns.activity: config.ACTIVITY,
            columns.timestamp: config.TIMESTAMP,
        }
    )
    n_cases = int(canonical[config.CASE_ID].nunique(dropna=True))
    n_events = int(len(canonical))
    signature = _data_signature(working, columns, n_cases, n_events)

    event_log = pm4py.convert_to_event_log(
        canonical,
        case_id_key=config.CASE_ID,
    )

    return PreparedLog(
        log=event_log,
        signature=signature,
        n_cases=n_cases,
        n_events=n_events,
        warnings=warnings,
    )


__all__ = [
    "DEFAULT_MAPPING",
    "normalize_mapping",
    "prepare_log",
]
