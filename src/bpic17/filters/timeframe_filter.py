"""Timeframe Filter for filtering event logs within a date range."""
from __future__ import annotations

import pandas as pd
from bpic17 import config
from bpic17.filters.base import BaseFilter


class TimeframeFilter(BaseFilter):
    """Filters event logs based on timestamp range."""

    def __init__(
        self,
        start_date: str | pd.Timestamp | None = None,
        end_date: str | pd.Timestamp | None = None,
        mode: str = "intersecting",  # "intersecting" (case has >=1 event in range), "trim" (keep only events in range), "complete" (all events in range)
        filter_id: str | None = None,
    ) -> None:
        super().__init__(filter_id=filter_id)
        self.start_date = pd.to_datetime(start_date, utc=True) if start_date else None
        self.end_date = pd.to_datetime(end_date, utc=True) if end_date else None
        self.mode = str(mode).lower().strip()

        if self.start_date is not None and self.end_date is not None:
            if self.start_date > self.end_date:
                raise ValueError("Tanggal awal tidak boleh melebihi tanggal akhir.")

    @property
    def name(self) -> str:
        return "Timeframe Filter"

    @property
    def description(self) -> str:
        s = self.start_date.strftime("%Y-%m-%d %H:%M") if self.start_date is not None else "Start"
        e = self.end_date.strftime("%Y-%m-%d %H:%M") if self.end_date is not None else "End"
        mode_label = {
            "intersecting": "Intersecting cases",
            "trim": "Trim events",
            "complete": "Complete cases",
        }.get(self.mode, self.mode)
        return f"{s} s/d {e} ({mode_label})"

    def apply(self, df: pd.DataFrame) -> pd.DataFrame:
        if df.empty or config.TIMESTAMP not in df.columns:
            return df.copy()

        ts = pd.to_datetime(df[config.TIMESTAMP], utc=True, errors="coerce")
        in_range = pd.Series(True, index=df.index)
        if self.start_date is not None:
            in_range &= (ts >= self.start_date)
        if self.end_date is not None:
            in_range &= (ts <= self.end_date)

        if self.mode == "trim":
            # Keep only events that fall strictly within the time range
            return df.loc[in_range].copy()

        if config.CASE_ID not in df.columns:
            return df.loc[in_range].copy()

        if self.mode == "complete":
            # All events in the case must fall within the range
            cases_outside = df.loc[~in_range, config.CASE_ID].dropna().unique()
            all_cases = df[config.CASE_ID].dropna().unique()
            valid_cases = set(all_cases) - set(cases_outside)
            return df[df[config.CASE_ID].isin(valid_cases)].copy()

        # Default "intersecting": keep entire trace of cases that have >= 1 event in range
        qualifying_cases = df.loc[in_range, config.CASE_ID].dropna().unique()
        return df[df[config.CASE_ID].isin(qualifying_cases)].copy()

    def to_dict(self) -> dict:
        d = super().to_dict()
        d.update({
            "start_date": str(self.start_date) if self.start_date is not None else None,
            "end_date": str(self.end_date) if self.end_date is not None else None,
            "mode": self.mode,
        })
        return d
