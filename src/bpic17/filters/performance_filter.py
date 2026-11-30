"""Performance Filter based on case duration and/or event count."""
from __future__ import annotations

import pandas as pd
from bpic17 import config
from bpic17.core.durations import case_durations
from bpic17.filters.base import BaseFilter


class PerformanceFilter(BaseFilter):
    """Filters cases based on duration thresholds and/or event count."""

    def __init__(
        self,
        min_duration_days: float | None = None,
        max_duration_days: float | None = None,
        min_events: int | None = None,
        max_events: int | None = None,
        filter_id: str | None = None,
    ) -> None:
        super().__init__(filter_id=filter_id)
        self.min_duration_days = float(min_duration_days) if min_duration_days is not None else None
        self.max_duration_days = float(max_duration_days) if max_duration_days is not None else None
        self.min_events = int(min_events) if min_events is not None else None
        self.max_events = int(max_events) if max_events is not None else None

        if (
            self.min_duration_days is not None
            and self.max_duration_days is not None
            and self.min_duration_days > self.max_duration_days
        ):
            raise ValueError("Durasi minimum tidak boleh lebih besar dari durasi maksimum.")

        if (
            self.min_events is not None
            and self.max_events is not None
            and self.min_events > self.max_events
        ):
            raise ValueError("Jumlah event minimum tidak boleh lebih besar dari maksimum.")

    @property
    def name(self) -> str:
        return "Performance Filter"

    @property
    def description(self) -> str:
        parts = []
        if self.min_duration_days is not None or self.max_duration_days is not None:
            min_d = f"{self.min_duration_days:.1f}d" if self.min_duration_days is not None else "0d"
            max_d = f"{self.max_duration_days:.1f}d" if self.max_duration_days is not None else "∞"
            parts.append(f"Durasi: [{min_d} - {max_d}]")
        if self.min_events is not None or self.max_events is not None:
            min_e = f"{self.min_events}" if self.min_events is not None else "1"
            max_e = f"{self.max_events}" if self.max_events is not None else "∞"
            parts.append(f"Events: [{min_e} - {max_e}]")
        return ", ".join(parts) if parts else "Performance (no thresholds)"

    def apply(self, df: pd.DataFrame) -> pd.DataFrame:
        if df.empty or config.CASE_ID not in df.columns:
            return df.copy()

        qualifying_cases = set(df[config.CASE_ID].dropna().unique())

        # 1. Filter by duration if specified
        if (
            (self.min_duration_days is not None or self.max_duration_days is not None)
            and config.TIMESTAMP in df.columns
        ):
            durations = case_durations(df)  # pd.Series with timedelta indexed by case_id
            days = durations.dt.total_seconds() / 86_400.0

            dur_mask = pd.Series(True, index=days.index)
            if self.min_duration_days is not None:
                dur_mask &= (days >= self.min_duration_days)
            if self.max_duration_days is not None:
                dur_mask &= (days <= self.max_duration_days)

            valid_duration_cases = set(days[dur_mask].index)
            qualifying_cases &= valid_duration_cases

        # 2. Filter by event count per case if specified
        if self.min_events is not None or self.max_events is not None:
            counts = df.groupby(config.CASE_ID, sort=False).size()

            count_mask = pd.Series(True, index=counts.index)
            if self.min_events is not None:
                count_mask &= (counts >= self.min_events)
            if self.max_events is not None:
                count_mask &= (counts <= self.max_events)

            valid_count_cases = set(counts[count_mask].index)
            qualifying_cases &= valid_count_cases

        return df[df[config.CASE_ID].isin(qualifying_cases)].copy()

    def to_dict(self) -> dict:
        d = super().to_dict()
        d.update({
            "min_duration_days": self.min_duration_days,
            "max_duration_days": self.max_duration_days,
            "min_events": self.min_events,
            "max_events": self.max_events,
        })
        return d
