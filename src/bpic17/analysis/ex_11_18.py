"""Exercise 11.18: complete occurrence oleh resource yang sama.

Aturan soal memakai kemunculan berstatus ``complete`` dari aktivitas terpilih.
Case lolos bila ada satu resource yang menangani
minimal dua complete occurrence pada case tersebut. Resource kosong (``None``,
``NaN``, string kosong, atau whitespace) tidak pernah dianggap resource yang
sama. Satu case dihitung satu kali walau beberapa resource memenuhi syarat.
"""

from __future__ import annotations

import pandas as pd

from bpic17 import config
from bpic17.analysis.bpic17_case_study import ACT_W_FRAUD
from bpic17.core.durations import mean_cycle_days
from bpic17.core.filters import get_complete_occurrences
from bpic17.models import AnalysisResult

CODE = "11.18"
TITLE = "Case dengan minimal dua complete {activity} oleh resource sama"
RULE = (
    "Hitung kemunculan berstatus complete aktivitas {activity} per "
    "kombinasi case dan resource; case lolos bila ada resource dengan jumlah "
    "minimal 2. Resource kosong tidak dianggap sebagai resource. Satu case "
    "dihitung satu kali."
)
MIN_OCCURRENCES = 2
EMPTY_RESOURCE_NOTE = (
    "Resource None, NaN, string kosong, atau whitespace tidak dianggap "
    "sebagai resource yang sama"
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
            f"{EMPTY_RESOURCE_NOTE}; 0 event complete dikecualikan.",
        ],
        details={
            "unit": "cases",
            "activity": activity,
            "passing_threshold": MIN_OCCURRENCES,
            "resource_counts": {},
            "n_complete_events": 0,
            "n_empty_resource_events": 0,
        },
    )


def _resource_series(complete: pd.DataFrame) -> pd.Series:
    """Resource dinormalisasi tanpa menganggap kosong sebagai nilai."""
    if config.RESOURCE in complete.columns:
        return complete[config.RESOURCE].astype("string").str.strip()
    return pd.Series(pd.NA, index=complete.index, dtype="string")


def _complete_evidence(
    marked: pd.DataFrame,
    complete: pd.DataFrame,
    passing_case_values: list,
) -> pd.DataFrame:
    """Event complete dari resource yang memenuhi ambang, posisi trace utuh."""
    if complete.empty or not passing_case_values:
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
        work["_row_id"].isin(complete["_row_id"])
        & work[config.CASE_ID].isin(passing_case_values)
    ]

    evidence = pd.DataFrame(
        {
            "case_id": selected[config.CASE_ID].astype(str),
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


def run_11_18(df: pd.DataFrame) -> AnalysisResult:
    """Run the exercise with the BPIC17 study case defaults."""
    return run_11_18_for_activity(df)


def run_11_18_for_activity(
    df: pd.DataFrame, *, activity: str = ACT_W_FRAUD
) -> AnalysisResult:
    """Hitung case dengan >= 2 complete occurrence oleh resource yang sama.

    Complete occurrence diambil lewat ``get_complete_occurrences`` (A4), lalu
    dikelompokkan per ``(case, resource)``. Resource kosong dibuang dari
    grouping dan jumlah event yang dikecualikan dicatat di ``notes``. Durasi
    didelegasikan ke ``mean_cycle_days`` milik A1 dan dihitung dari trace utuh.
    """
    if df.empty:
        return _empty_result(activity)

    required = [config.CASE_ID, config.ACTIVITY, config.TIMESTAMP]
    missing = [column for column in required if column not in df.columns]
    if missing:
        raise KeyError("Kolom wajib tidak ditemukan: " + ", ".join(missing))

    marked = df.copy()
    marked["_row_id"] = range(len(marked))

    complete = get_complete_occurrences(marked, activity)
    normalized = _resource_series(complete)
    valid_mask = normalized.notna() & normalized.ne("").fillna(False)

    valid = pd.DataFrame(
        {
            config.CASE_ID: complete.loc[valid_mask, config.CASE_ID],
            "_resource": normalized.loc[valid_mask],
        }
    )
    counts = valid.groupby(
        [config.CASE_ID, "_resource"],
        sort=False,
    ).size()
    passing_counts = counts.loc[counts >= MIN_OCCURRENCES]
    passing_case_values = list(
        dict.fromkeys(passing_counts.index.get_level_values(0).tolist())
    )
    case_ids = [str(value) for value in passing_case_values]

    qualifying_pairs = {
        (str(case_id), str(resource))
        for case_id, resource in passing_counts.index.tolist()
    }
    qualifying_flags = [
        bool(is_valid)
        and (str(case_id), str(resource)) in qualifying_pairs
        for is_valid, case_id, resource in zip(
            valid_mask,
            complete[config.CASE_ID],
            normalized,
        )
    ]
    qualifying_complete = complete.loc[
        pd.Series(qualifying_flags, index=complete.index, dtype=bool)
    ]

    resource_counts: dict[str, dict[str, int]] = {}
    for (case_id, resource), count in counts.items():
        resource_counts.setdefault(str(case_id), {})[str(resource)] = int(count)

    denominator = int(marked[config.CASE_ID].nunique(dropna=True))
    n_cases = len(case_ids)

    mean_days = None
    if passing_case_values:
        value = mean_cycle_days(df, passing_case_values)
        mean_days = float(value) if value is not None else None

    evidence = _complete_evidence(
        marked,
        qualifying_complete,
        passing_case_values,
    )
    empty_count = int((~valid_mask).sum())

    notes = [
        (
            "Satu case dihitung satu kali walau lebih dari satu resource "
            f"memenuhi ambang >= {MIN_OCCURRENCES}."
        ),
        (
            "Hanya event berstatus complete yang dihitung; schedule, start, "
            "ate_abort, dan status lain diabaikan."
        ),
        (
            f"{EMPTY_RESOURCE_NOTE}; {empty_count} event complete "
            "dikecualikan karena resource kosong."
        ),
        "Denominator adalah seluruh case pada log aktif.",
        (
            "Cycle time, bila tersedia, dihitung dari trace utuh dan bukan "
            "hanya dari event aktivitas ini."
        ),
        (
            "Evidence hanya memuat event complete dari kombinasi (case, "
            "resource) yang memenuhi ambang minimal 2, dengan role='complete' "
            "dan posisi pada trace utuh."
        ),
    ]

    if config.LIFECYCLE not in df.columns:
        notes.append(
            "PERINGATAN: kolom lifecycle:transition tidak ditemukan; semua "
            "event aktivitas target dianggap complete, sehingga hasilnya "
            "mungkin berbeda dari definisi soal."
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
        case_ids=case_ids,
        evidence=evidence,
        notes=notes,
        details={
            "unit": "cases",
            "activity": activity,
            "passing_threshold": MIN_OCCURRENCES,
            "resource_counts": resource_counts,
            "n_complete_events": int(len(complete)),
            "n_empty_resource_events": empty_count,
        },
    )
