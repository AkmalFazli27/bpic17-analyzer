from __future__ import annotations

import pandas as pd

from bpic17 import config
from bpic17.core.durations import mean_cycle_days
from bpic17.core.filters_contains import filter_contains
from bpic17.core.filters_endpoint import filter_endpoint
from bpic17.models import AnalysisResult


def _empty_evidence() -> pd.DataFrame:
    return pd.DataFrame(columns=config.EVIDENCE_COLUMNS)


def _activity_mask(series: pd.Series, activity: str) -> pd.Series:
    return (
        series.astype("string")
        .str.strip()
        .str.casefold()
        .eq(activity.strip().casefold())
        .fillna(False)
    )


def _trigger_evidence(
    df: pd.DataFrame,
    case_ids: list[str],
    activity: str,
    last_only: bool = False,
) -> pd.DataFrame:
    """Event pemicu untuk case terpilih, dengan posisi trace utuh.

    ``last_only=True`` dipakai untuk endpoint E: hanya event terakhir per
    case yang dipertahankan sebelum pencocokan activity.
    """
    if df.empty or not case_ids:
        return _empty_evidence()

    work = df.copy().reset_index(drop=True)
    if config.ORDER not in work.columns:
        work[config.ORDER] = range(len(work))

    work = work.sort_values(
        [config.CASE_ID, config.TIMESTAMP, config.ORDER],
        kind="mergesort",
    )
    work["_position"] = work.groupby(config.CASE_ID, sort=False).cumcount()

    selected = work.loc[work[config.CASE_ID].isin(case_ids)].copy()
    if last_only:
        selected = selected.groupby(config.CASE_ID, sort=False).tail(1)

    selected = selected.loc[_activity_mask(selected[config.ACTIVITY], activity)]

    evidence = pd.DataFrame(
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
            "role": "trigger",
        }
    )
    return evidence.loc[:, config.EVIDENCE_COLUMNS].reset_index(drop=True)


def _mean_days(
    df: pd.DataFrame,
    case_ids: list[str],
) -> float | None:
    if not case_ids:
        return None
    value = mean_cycle_days(df, case_ids)
    return float(value) if value is not None else None


def run_de(df: pd.DataFrame) -> list[AnalysisResult]:
    """Jawab Exercise 11.7 D dan E dari log aktif.

    D memilih case yang memuat minimal satu ``O_Refused``. E memilih case yang
    event terakhirnya ``O_Cancelled``. Keduanya memakai trace utuh untuk
    menghitung cycle time dan tidak dipaksa saling eksklusif.
    """
    all_case_ids = (
        df[config.CASE_ID].dropna().unique().tolist() if not df.empty else []
    )
    total_cases = len(all_case_ids)

    refused_case_ids = filter_contains(df, config.ACT_O_REFUSED)
    cancelled_case_ids = filter_endpoint(df, config.ACT_O_CANCELLED)

    refused_count = len(refused_case_ids)
    cancelled_count = len(cancelled_case_ids)

    refused_evidence = _trigger_evidence(
        df,
        refused_case_ids,
        config.ACT_O_REFUSED,
    )
    cancelled_evidence = _trigger_evidence(
        df,
        cancelled_case_ids,
        config.ACT_O_CANCELLED,
        last_only=True,
    )

    result_d = AnalysisResult(
        code="11.7-D",
        title="Case dengan O_Refused (unsuccessful)",
        rule=(
            f"Pilih case yang memuat minimal satu event "
            f"{config.ACT_O_REFUSED}; hitung jumlah case dan rata-rata "
            "cycle time dari trace utuh."
        ),
        n_cases=refused_count,
        denominator=total_cases,
        percentage=(
            refused_count / total_cases * 100.0 if total_cases else None
        ),
        mean_cycle_days=_mean_days(df, refused_case_ids),
        case_ids=refused_case_ids,
        evidence=refused_evidence,
        notes=[
            (
                "Case dengan O_Refused dan O_Accepted dapat lolos filter C "
                "dan D; keduanya tidak dipaksa saling eksklusif."
            ),
            (
                f"Case dengan beberapa event {config.ACT_O_REFUSED} tetap "
                "dihitung satu kali."
            ),
            (
                "Cycle time dihitung dari seluruh event dalam case, bukan "
                f"hanya event {config.ACT_O_REFUSED}."
            ),
            "Denominator adalah seluruh case pada log aktif.",
            (
                "Evidence memuat semua event "
                f"{config.ACT_O_REFUSED} pada case terpilih dengan "
                "role='trigger'."
            ),
        ],
        details={
            "unit": "days",
            "trigger_activity": config.ACT_O_REFUSED,
            "n_trigger_events": int(len(refused_evidence)),
        },
    )

    result_e = AnalysisResult(
        code="11.7-E",
        title="Case yang berakhir O_Cancelled (canceled)",
        rule=(
            f"Pilih case yang event terakhirnya {config.ACT_O_CANCELLED}; "
            "hitung jumlah case dan rata-rata cycle time dari trace utuh."
        ),
        n_cases=cancelled_count,
        denominator=total_cases,
        percentage=(
            cancelled_count / total_cases * 100.0 if total_cases else None
        ),
        mean_cycle_days=_mean_days(df, cancelled_case_ids),
        case_ids=cancelled_case_ids,
        evidence=cancelled_evidence,
        notes=[
            (
                "E memeriksa event terakhir pada trace, bukan keberadaan "
                f"{config.ACT_O_CANCELLED} di mana pun."
            ),
            (
                f"{config.ACT_O_CANCELLED} di tengah trace yang diikuti "
                "event lain tidak dihitung canceled."
            ),
            "Satu case dihitung satu kali.",
            (
                "Cycle time dihitung dari seluruh event dalam case, bukan "
                "hanya event terakhir."
            ),
            "Denominator adalah seluruh case pada log aktif.",
            (
                "Evidence memuat event terakhir "
                f"{config.ACT_O_CANCELLED} per case dengan role='trigger'."
            ),
        ],
        details={
            "unit": "days",
            "trigger_activity": config.ACT_O_CANCELLED,
            "n_trigger_events": int(len(cancelled_evidence)),
        },
    )

    return [result_d, result_e]
