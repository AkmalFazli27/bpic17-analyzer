from __future__ import annotations

import pandas as pd

from bpic17.config import ACTIVITY, CASE_ID, TIMESTAMP
from bpic17.core.durations import case_durations, mean_cycle_days
from bpic17.models import OverviewStats


def build_overview(df: pd.DataFrame) -> OverviewStats:
    """Build the summary used by the Overview panel from the active log."""
    if df.empty:
        empty_counts = pd.Series(dtype="int64", name="count")
        empty_durations = pd.DataFrame(columns=["case_id", "duration_days"])
        return OverviewStats(0, 0, empty_counts, None, None, None, empty_durations)

    required = [CASE_ID, ACTIVITY, TIMESTAMP]
    missing = [column for column in required if column not in df.columns]
    if missing:
        raise KeyError("Kolom wajib tidak ditemukan: " + ", ".join(missing))

    timestamps = pd.to_datetime(
        df[TIMESTAMP], errors="coerce", utc=True, format="mixed"
    )
    durations = case_durations(df)
    duration_table = (
        durations.rename("duration")
        .dt.total_seconds()
        .div(86_400)
        .rename("duration_days")
        .rename_axis("case_id")
        .reset_index()
    )
    return OverviewStats(
        n_cases=int(df[CASE_ID].nunique(dropna=True)),
        n_events=len(df),
        activity_counts=df[ACTIVITY].value_counts(),
        start_time=timestamps.min(),
        end_time=timestamps.max(),
        mean_cycle_days=mean_cycle_days(df),
        case_durations=duration_table,
    )
