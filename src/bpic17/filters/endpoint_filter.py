"""Endpoints Filter for filtering cases by their start and/or end activity."""
from __future__ import annotations

import pandas as pd
from bpic17 import config
from bpic17.filters.base import BaseFilter


class EndpointsFilter(BaseFilter):
    """Filters cases whose first event or last event matches specified activities."""

    def __init__(
        self,
        start_activity: str | None = None,
        end_activity: str | None = None,
        filter_id: str | None = None,
    ) -> None:
        super().__init__(filter_id=filter_id)
        self.start_activity = start_activity.strip() if start_activity else None
        self.end_activity = end_activity.strip() if end_activity else None

    @property
    def name(self) -> str:
        return "Endpoints Filter"

    @property
    def description(self) -> str:
        parts = []
        if self.start_activity:
            parts.append(f"Mulai: '{self.start_activity}'")
        if self.end_activity:
            parts.append(f"Selesai: '{self.end_activity}'")
        return ", ".join(parts) if parts else "Endpoints (semua)"

    def apply(self, df: pd.DataFrame) -> pd.DataFrame:
        if df.empty or config.CASE_ID not in df.columns or config.ACTIVITY not in df.columns:
            return df.copy()

        if not self.start_activity and not self.end_activity:
            return df.copy()

        work = df.copy()
        if config.ORDER not in work.columns:
            work[config.ORDER] = range(len(work))

        # Ensure correct temporal ordering per trace
        sort_cols = [config.CASE_ID]
        if config.TIMESTAMP in work.columns:
            work["_temp_ts"] = pd.to_datetime(work[config.TIMESTAMP], errors="coerce", utc=True)
            sort_cols.extend(["_temp_ts", config.ORDER])
        else:
            sort_cols.append(config.ORDER)

        work = work.sort_values(sort_cols, kind="mergesort")

        matching_cases = set(work[config.CASE_ID].dropna().unique())

        if self.start_activity:
            first_events = work.groupby(config.CASE_ID, sort=False).head(1)
            first_clean = first_events[config.ACTIVITY].astype("string").str.strip().str.casefold()
            target_start = self.start_activity.casefold()
            start_mask = first_clean.eq(target_start)
            valid_start_cases = set(first_events.loc[start_mask, config.CASE_ID].dropna().unique())
            matching_cases &= valid_start_cases

        if self.end_activity:
            last_events = work.groupby(config.CASE_ID, sort=False).tail(1)
            last_clean = last_events[config.ACTIVITY].astype("string").str.strip().str.casefold()
            target_end = self.end_activity.casefold()
            end_mask = last_clean.eq(target_end)
            valid_end_cases = set(last_events.loc[end_mask, config.CASE_ID].dropna().unique())
            matching_cases &= valid_end_cases

        return df[df[config.CASE_ID].isin(matching_cases)].copy()

    def to_dict(self) -> dict:
        d = super().to_dict()
        d.update({
            "start_activity": self.start_activity,
            "end_activity": self.end_activity,
        })
        return d
