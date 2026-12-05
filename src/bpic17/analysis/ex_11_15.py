"""Exercise 11.15: case dengan minimal dua complete occurrence.

Aturan soal memakai kemunculan berstatus ``complete`` saja. Varian pembanding
"semua status" dihitung dengan aturan yang sama (>= 2 event) tanpa filter
lifecycle, dan kedua angka dilaporkan di ``notes`` agar selisih dengan alat
lain dapat dijelaskan dari data, bukan dari angka yang di-hard-code.
"""

from __future__ import annotations

import pandas as pd

from bpic17 import config
from bpic17.analysis.bpic17_case_study import ACT_W_FRAUD
from bpic17.core.durations import mean_cycle_days
from bpic17.core.filters import get_complete_occurrences
from bpic17.models import AnalysisResult

CODE = "11.15"
TITLE = "Case dengan minimal dua complete {activity}"
RULE = (
    "Hitung kemunculan berstatus complete aktivitas {activity} per case; "
    "case lolos bila jumlahnya minimal 2. Satu case dihitung satu kali."
)
MIN_OCCURRENCES = 2


def _activity_mask(series: pd.Series, activity: str) -> pd.Series:
    """Mask aktivitas target dengan normalisasi spasi dan huruf kecil."""
    return (
        series.astype("string")
        .str.strip()
        .str.casefold()
        .eq(activity.strip().casefold())
        .fillna(False)
    )


def _empty_evidence() -> pd.DataFrame:
    return pd.DataFrame(columns=config.EVIDENCE_COLUMNS)


def _empty_result(activity: str) -> AnalysisResult:
    return AnalysisResult(
        code=CODE,
        title=TITLE.format(activity=activity),
        rule=RULE.format(activity=activity),
        n_cases=0,
        denominator=0,
        percentage=None,
        mean_cycle_days=None,
        case_ids=[],
        evidence=_empty_evidence(),
        notes=[
            "Log kosong: tidak ada case maupun event untuk dievaluasi.",
            (
                "Perbandingan: complete-only 0 case; semua status dengan "
                f"aturan >= {MIN_OCCURRENCES} 0 case; selisih 0 case."
            ),
        ],
        details={
            "unit": "cases",
            "activity": activity,
            "passing_threshold": MIN_OCCURRENCES,
            "complete_counts": {},
            "n_complete_events": 0,
            "n_all_status_events": 0,
            "all_status_n_cases": 0,
        },
    )


def _complete_evidence(
    marked: pd.DataFrame,
    complete_row_ids: pd.Series,
    case_ids: list[str],
) -> pd.DataFrame:
    """Event complete terpilih dengan posisi 0-based pada trace utuh."""
    if not case_ids:
        return _empty_evidence()

    work = marked.copy()
    if config.ORDER not in work.columns:
        work[config.ORDER] = range(len(work))

    work = work.sort_values(
        [config.CASE_ID, config.TIMESTAMP, config.ORDER],
        kind="mergesort",
    )
    work["_position"] = work.groupby(config.CASE_ID, sort=False).cumcount()

    selected = work.loc[
        work["_row_id"].isin(complete_row_ids)
        & work[config.CASE_ID].isin(case_ids)
    ]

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
            "role": "complete",
        }
    )
    return evidence.loc[:, config.EVIDENCE_COLUMNS].reset_index(drop=True)


def run_11_15(df: pd.DataFrame) -> AnalysisResult:
    """Run the exercise with the BPIC17 study case defaults."""
    return run_11_15_for_activity(df)


def run_11_15_for_activity(
    df: pd.DataFrame, *, activity: str = ACT_W_FRAUD
) -> AnalysisResult:
    """Hitung case dengan minimal dua complete occurrence aktivitas target.

    Complete occurrence diambil lewat ``get_complete_occurrences`` (A4), lalu
    dihitung per case dengan ``groupby``. Varian semua status memakai aturan
    yang sama tanpa filter lifecycle. Durasi didelegasikan ke
    ``mean_cycle_days`` milik A1 dan dihitung dari trace utuh.
    """
    if df.empty:
        return _empty_result(activity)

    marked = df.copy()
    marked["_row_id"] = range(len(marked))

    complete = get_complete_occurrences(marked, activity)
    complete_counts = complete.groupby(config.CASE_ID, sort=False).size()
    passing_counts = complete_counts.loc[complete_counts >= MIN_OCCURRENCES]
    passing_ids = passing_counts.index.tolist()

    all_status_events = marked.loc[_activity_mask(marked[config.ACTIVITY], activity)]
    all_status_counts = all_status_events.groupby(
        config.CASE_ID,
        sort=False,
    ).size()
    all_status_n_cases = int((all_status_counts >= MIN_OCCURRENCES).sum())

    denominator = int(marked[config.CASE_ID].nunique())
    n_cases = len(passing_ids)

    mean_days = None
    if passing_ids:
        value = mean_cycle_days(df, passing_ids)
        mean_days = float(value) if value is not None else None

    evidence = _complete_evidence(
        marked,
        complete["_row_id"],
        passing_ids,
    )

    notes = [
        "Satu case dihitung satu kali walau aktivitas muncul lebih dari "
        f"{MIN_OCCURRENCES} kali.",
        (
            "Hanya event berstatus complete yang dihitung; schedule, start, "
            "ate_abort, dan status lain diabaikan."
        ),
        (
            f"Perbandingan: complete-only {n_cases} case; semua status dengan "
            f"aturan >= {MIN_OCCURRENCES} {all_status_n_cases} case; selisih "
            f"{all_status_n_cases - n_cases} case."
        ),
        (
            "Selisih berasal dari event aktivitas berstatus selain complete "
            "yang ikut terhitung pada varian semua status."
        ),
        "Denominator adalah seluruh case pada log aktif.",
        (
            "Cycle time, bila tersedia, dihitung dari trace utuh dan bukan "
            "hanya dari event aktivitas ini."
        ),
        (
            "Evidence memuat seluruh event complete yang dihitung untuk case "
            "terpilih dengan role='complete'."
        ),
    ]

    lifecycle_missing = config.LIFECYCLE not in df.columns
    if lifecycle_missing:
        notes.append(
            "PERINGATAN: kolom lifecycle:transition tidak ditemukan; semua "
            "event aktivitas dianggap complete, sehingga hitungan complete-only "
            "sama dengan semua status dan hasilnya mungkin berbeda dari "
            "definisi soal."
        )

    return AnalysisResult(
        code=CODE,
        title=TITLE.format(activity=activity),
        rule=RULE.format(activity=activity),
        n_cases=n_cases,
        denominator=denominator,
        percentage=(
            n_cases / denominator * 100.0 if denominator else None
        ),
        mean_cycle_days=mean_days,
        case_ids=passing_ids,
        evidence=evidence,
        notes=notes,
        details={
            "unit": "cases",
            "activity": activity,
            "passing_threshold": MIN_OCCURRENCES,
            "complete_counts": complete_counts.astype(int).to_dict(),
            "n_complete_events": int(len(complete)),
            "n_all_status_events": int(len(all_status_events)),
            "all_status_n_cases": all_status_n_cases,
        },
    )
