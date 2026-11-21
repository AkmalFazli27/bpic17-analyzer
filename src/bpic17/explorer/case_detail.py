from __future__ import annotations

import pandas as pd

from bpic17 import config
from bpic17.models import AnalysisResult


def _empty_events() -> pd.DataFrame:
    return pd.DataFrame(columns=config.EVIDENCE_COLUMNS)


def get_case_events(df: pd.DataFrame, case_id: str) -> pd.DataFrame:
    """Kembalikan event satu case dalam urutan trace.

    Urutan memakai ``(time:timestamp, _order)`` dan ``position`` 0-based.
    Kolom lifecycle/resource tetap ada; nilainya kosong jika atribut tersebut
    tidak tersedia di log. Fungsi ini tidak mengubah DataFrame masukan.
    """
    if df.empty:
        return _empty_events()

    work = df.copy()
    if config.ORDER not in work.columns:
        work[config.ORDER] = range(len(work))

    case_mask = (
        work[config.CASE_ID]
        .astype("string")
        .eq(str(case_id))
        .fillna(False)
    )
    selected = work.loc[case_mask].copy()
    if selected.empty:
        return _empty_events()

    selected = selected.sort_values(
        [config.TIMESTAMP, config.ORDER],
        kind="mergesort",
    ).reset_index(drop=True)
    selected["_position"] = range(len(selected))

    events = pd.DataFrame(
        {
            "case_id": selected[config.CASE_ID],
            "activity": selected[config.ACTIVITY],
            "timestamp": selected[config.TIMESTAMP],
            "lifecycle": (
                selected[config.LIFECYCLE]
                if config.LIFECYCLE in selected.columns
                else None
            ),
            "resource": (
                selected[config.RESOURCE]
                if config.RESOURCE in selected.columns
                else None
            ),
            "position": selected["_position"].astype(int),
            "role": "event",
        }
    )
    return events.loc[:, config.EVIDENCE_COLUMNS].reset_index(drop=True)


def search_cases(case_ids: list[str], query: str) -> list[str]:
    """Cari case ID dengan substring, tanpa peduli huruf besar/kecil."""
    query_normalized = str(query).strip().casefold()
    if not query_normalized:
        return list(case_ids)

    return [
        case_id
        for case_id in case_ids
        if query_normalized in str(case_id).casefold()
    ]


def case_memberships(
    df: pd.DataFrame,
    case_id: str,
    results: list[AnalysisResult],
) -> list[str]:
    """Kode analisis yang memasukkan ``case_id`` dalam hasilnya.

    ``df`` disediakan untuk pemakaian GUI yang mungkin ingin memvalidasi
    keberadaan case; fungsi ini sendiri bekerja dari daftar ``AnalysisResult``.
    """
    _ = df
    target = str(case_id)
    return [
        result.code
        for result in results
        if target in {str(item) for item in result.case_ids}
    ]
