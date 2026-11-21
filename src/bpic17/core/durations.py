from __future__ import annotations

import pandas as pd

from bpic17.config import CASE_ID, TIMESTAMP


def case_durations(df: pd.DataFrame) -> pd.Series:
    """Return full-trace duration for every case as a Timedelta series."""
    if CASE_ID not in df.columns or TIMESTAMP not in df.columns:
        raise KeyError(f"Log harus memiliki kolom {CASE_ID!r} dan {TIMESTAMP!r}.")

    timestamps = pd.to_datetime(
        df[TIMESTAMP], errors="coerce", utc=True, format="mixed"
    )
    bounds = (
        pd.DataFrame({CASE_ID: df[CASE_ID], TIMESTAMP: timestamps})
        .groupby(CASE_ID, sort=False, dropna=True)[TIMESTAMP]
        .agg(["min", "max"])
    )
    durations = bounds["max"] - bounds["min"]
    durations.name = "duration"
    return durations


def mean_cycle_days(df: pd.DataFrame, case_ids=None) -> float | None:
    """Return the mean full-trace case duration in days, or ``None`` if empty."""
    durations = case_durations(df)
    if case_ids is not None:
        if isinstance(case_ids, str):
            case_ids = [case_ids]
        selected_ids = list(dict.fromkeys(case_ids))
        durations = durations.reindex(selected_ids).dropna()

    if durations.empty:
        return None
    return float(durations.dt.total_seconds().mean() / 86_400)
