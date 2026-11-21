from __future__ import annotations

import pandas as pd

from bpic17.config import (
    ACTIVITY,
    CASE_ID,
    EVIDENCE_COLUMNS,
    LIFECYCLE,
    ORDER,
    RESOURCE,
    TIMESTAMP,
    ACT_O_ACCEPTED,
    ACT_O_CANCELLED,
)
from bpic17.core.durations import mean_cycle_days
from bpic17.models import AnalysisResult


def run_11_22(df: pd.DataFrame) -> AnalysisResult:
    """Find cases where ``O_Cancelled`` is eventually followed by ``O_Accepted``.

    This is deliberately a case-level analysis: a qualifying case is counted
    once even if it contains several qualifying event pairs.
    """
    required = [CASE_ID, ACTIVITY, TIMESTAMP]
    missing = [column for column in required if column not in df.columns]
    if missing:
        raise KeyError("Kolom wajib tidak ditemukan: " + ", ".join(missing))

    if df.empty:
        return _result([], [], 0, pd.DataFrame(columns=EVIDENCE_COLUMNS))

    ordered = df.copy()
    ordered["_timestamp_sort"] = pd.to_datetime(
        ordered[TIMESTAMP], errors="coerce", utc=True, format="mixed"
    )
    if ORDER not in ordered.columns:
        ordered[ORDER] = range(len(ordered))
    ordered = ordered.sort_values(
        [CASE_ID, "_timestamp_sort", ORDER], kind="stable"
    ).reset_index(drop=True)

    cancelled = ACT_O_CANCELLED.casefold()
    accepted = ACT_O_ACCEPTED.casefold()
    activities = ordered[ACTIVITY].astype("string").str.strip().str.casefold()
    ordered["_is_cancelled"] = activities.eq(cancelled)
    ordered["_is_accepted"] = activities.eq(accepted)

    pairs: list[tuple[str, int, int]] = []
    evidence_rows: list[dict] = []
    matching_case_ids: list[str] = []
    for case_id, trace in ordered.groupby(CASE_ID, sort=False, dropna=True):
        trace = trace.reset_index(drop=True)
        cancelled_positions = trace.index[trace["_is_cancelled"]].tolist()
        accepted_positions = trace.index[trace["_is_accepted"]].tolist()
        if not cancelled_positions or not accepted_positions:
            continue

        trigger_position = cancelled_positions[0]
        match_position = next(
            (position for position in accepted_positions if position > trigger_position), None
        )
        if match_position is None:
            continue

        text_case_id = str(case_id)
        matching_case_ids.append(text_case_id)
        pairs.append((text_case_id, trigger_position, match_position))
        evidence_rows.extend(
            [
                _evidence_row(trace.iloc[trigger_position], text_case_id, trigger_position, "trigger"),
                _evidence_row(trace.iloc[match_position], text_case_id, match_position, "match"),
            ]
        )

    denominator = int(ordered[CASE_ID].nunique(dropna=True))
    evidence = pd.DataFrame(evidence_rows, columns=EVIDENCE_COLUMNS)
    return _result(matching_case_ids, pairs, denominator, evidence, df)


def _evidence_row(event: pd.Series, case_id: str, position: int, role: str) -> dict:
    return {
        "case_id": case_id,
        "activity": event[ACTIVITY],
        "timestamp": event[TIMESTAMP],
        "lifecycle": event.get(LIFECYCLE),
        "resource": event.get(RESOURCE),
        "position": position,
        "role": role,
    }


def _result(
    case_ids: list[str],
    pairs: list[tuple[str, int, int]],
    denominator: int,
    evidence: pd.DataFrame | None,
    df: pd.DataFrame | None = None,
) -> AnalysisResult:
    count = len(case_ids)
    return AnalysisResult(
        code="11.22",
        title="O_Cancelled eventually followed by O_Accepted",
        rule="Dalam satu case, O_Cancelled muncul sebelum O_Accepted.",
        n_cases=count,
        denominator=denominator,
        percentage=(count / denominator * 100) if denominator else None,
        mean_cycle_days=mean_cycle_days(df, case_ids) if case_ids and df is not None else None,
        case_ids=case_ids,
        evidence=evidence,
        notes=[
            "Analisis dihitung pada level case; setiap case hanya dihitung satu kali.",
            "Aturan ini bukan Exercise 11.7 E dan bukan analisis level offer.",
        ],
        details={"pairs": pairs},
    )
