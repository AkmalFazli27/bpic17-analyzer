from __future__ import annotations

import math

import pandas as pd

from bpic17 import config
from bpic17.analysis.bpic17_case_study import ACT_O_ACCEPTED
from bpic17.core.durations import mean_cycle_days
from bpic17.core.filters_contains import filter_contains
from bpic17.models import AnalysisResult


def _mean_or_none(df: pd.DataFrame, case_ids=None) -> float | None:
    """Bungkus helper durasi A1 dan ubah hasil non-finite menjadi ``None``.

    ``mean_cycle_days`` mengembalikan ``NaN`` bila seluruh timestamp case tidak
    dapat dibaca. Kontrak ``AnalysisResult`` memakai ``None`` untuk mean yang
    tidak tersedia, sehingga nilai non-finite tidak boleh bocor ke output.
    """
    value = mean_cycle_days(df, case_ids)
    if value is None:
        return None
    value = float(value)
    return value if math.isfinite(value) else None


def _unique_case_ids(df: pd.DataFrame) -> list[str]:
    """Case ID unik sesuai urutan kemunculan pertama pada log aktif."""
    if df.empty:
        return []
    return df[config.CASE_ID].dropna().unique().tolist()


def _empty_evidence() -> pd.DataFrame:
    return pd.DataFrame(columns=config.EVIDENCE_COLUMNS)


def _trigger_evidence(
    df: pd.DataFrame,
    case_ids: list[str],
    activity: str,
) -> pd.DataFrame:
    """Event pemicu untuk case terpilih dengan posisi 0-based pada trace utuh.

    ``position`` dihitung sebelum filter event sehingga evidence menunjukkan
    posisi event di dalam trace asli, bukan posisi di antara event pemicu.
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
    activities = selected[config.ACTIVITY].astype("string").str.strip()
    mask = activities.eq(activity.strip()).fillna(False)
    selected = selected.loc[mask]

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


def run_abc(df: pd.DataFrame) -> list[AnalysisResult]:
    """Run the exercise with the BPIC17 study case defaults."""
    return run_abc_for_activity(df)


def run_abc_for_activity(
    df: pd.DataFrame, *, accepted: str = ACT_O_ACCEPTED
) -> list[AnalysisResult]:
    """Jawab Exercise 11.7 A, B, dan C dari log aktif.

    A menghitung Case ID unik, B menghitung rata-rata cycle time seluruh case,
    dan C menghitung case yang memuat ``O_Accepted`` beserta rata-rata cycle
    time trace utuhnya.

    Durasi selalu dihitung oleh ``mean_cycle_days`` milik modul
    ``core.durations`` (A1). Modul ini sengaja tidak menduplikasi logika
    perhitungan durasi.
    """
    all_case_ids = _unique_case_ids(df)
    total_cases = len(all_case_ids)

    result_a = AnalysisResult(
        code="11.7-A",
        title="Total case",
        rule=(
            "Hitung jumlah Case ID unik pada log aktif; setiap case dihitung "
            "satu kali."
        ),
        n_cases=total_cases,
        denominator=total_cases,
        percentage=100.0 if total_cases else None,
        mean_cycle_days=None,
        case_ids=all_case_ids,
        evidence=None,
        notes=[
            "Satu Case ID unik dihitung satu kali.",
            "Denominator adalah seluruh case pada log aktif.",
        ],
        details={"unit": "cases"},
    )

    mean_all_days = _mean_or_none(df) if all_case_ids else None

    notes_b = [
        "Cycle time per case = timestamp event terakhir - timestamp event "
        "pertama.",
        "Rata-rata dihitung dalam hari dari seluruh case pada log aktif.",
    ]
    if total_cases and mean_all_days is None:
        notes_b.append(
            "Mean cycle time tidak tersedia karena tidak ada timestamp valid "
            "pada case."
        )

    result_b = AnalysisResult(
        code="11.7-B",
        title="Rata-rata cycle time seluruh case",
        rule=(
            "Hitung rata-rata cycle time seluruh case pada log aktif dari "
            "timestamp event pertama hingga terakhir setiap case."
        ),
        n_cases=total_cases,
        denominator=total_cases,
        percentage=None,
        mean_cycle_days=mean_all_days,
        case_ids=list(all_case_ids),
        evidence=None,
        notes=notes_b,
        details={"unit": "days"},
    )

    accepted_case_ids = filter_contains(df, accepted)
    accepted_count = len(accepted_case_ids)
    mean_accepted_days = (
        _mean_or_none(df, accepted_case_ids) if accepted_case_ids else None
    )

    evidence_c = _trigger_evidence(
        df,
        accepted_case_ids,
        accepted,
    )

    notes_c = [
        (
            f"Case dengan beberapa event {accepted} tetap "
            "dihitung satu kali."
        ),
        (
            "Cycle time dihitung dari seluruh event dalam case, bukan "
            f"hanya event {accepted}."
        ),
        "Denominator adalah seluruh case pada log aktif.",
        (
            "Evidence memuat semua event "
            f"{accepted} pada case terpilih dengan "
            "role='trigger'."
        ),
    ]
    if accepted_count and mean_accepted_days is None:
        notes_c.append(
            "Mean cycle time tidak tersedia karena tidak ada timestamp valid "
            "pada case terpilih."
        )

    result_c = AnalysisResult(
        code="11.7-C",
        title=f"Case dengan {accepted}",
        rule=(
            f"Pilih case yang memiliki minimal satu event "
            f"{accepted}; hitung jumlah case dan rata-rata cycle "
            "time dari trace utuh."
        ),
        n_cases=accepted_count,
        denominator=total_cases,
        percentage=(
            accepted_count / total_cases * 100.0 if total_cases else None
        ),
        mean_cycle_days=mean_accepted_days,
        case_ids=accepted_case_ids,
        evidence=evidence_c,
        notes=notes_c,
        details={
            "unit": "days",
            "trigger_activity": accepted,
            "n_trigger_events": int(len(evidence_c)),
        },
    )

    return [result_a, result_b, result_c]
