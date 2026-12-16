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
        mode: str = "intersecting",  # "intersecting", "trim", "complete", or "started_in"
        use_original_tz: bool = True,
        filter_id: str | None = None,
    ) -> None:
        super().__init__(filter_id=filter_id)
        start_parsed = pd.to_datetime(start_date) if start_date else None
        end_parsed = pd.to_datetime(end_date) if end_date else None

        self._start_has_tz = (
            start_parsed is not None and start_parsed.tzinfo is not None
        )
        self._end_has_tz = (
            end_parsed is not None and end_parsed.tzinfo is not None
        )
        self._start_naive = (
            start_parsed.tz_localize(None)
            if (start_parsed is not None and start_parsed.tzinfo is not None)
            else start_parsed
        )
        self._end_naive = (
            end_parsed.tz_localize(None)
            if (end_parsed is not None and end_parsed.tzinfo is not None)
            else end_parsed
        )

        self.start_date = pd.to_datetime(start_date, utc=True) if start_date else None
        self.end_date = pd.to_datetime(end_date, utc=True) if end_date else None
        self.mode = str(mode).lower().strip()
        self.use_original_tz = bool(use_original_tz)

        if self.start_date is not None and self.end_date is not None:
            if self.start_date > self.end_date:
                raise ValueError("Tanggal awal tidak boleh melebihi tanggal akhir.")

    @property
    def name(self) -> str:
        return "Timeframe Filter"

    @property
    def description(self) -> str:
        s_val = self._start_naive if (self.use_original_tz and not self._start_has_tz) else self.start_date
        e_val = self._end_naive if (self.use_original_tz and not self._end_has_tz) else self.end_date
        s = s_val.strftime("%Y-%m-%d %H:%M") if s_val is not None else "Start"
        e = e_val.strftime("%Y-%m-%d %H:%M") if e_val is not None else "End"
        mode_label = {
            "intersecting": "Intersecting cases",
            "trim": "Trim events",
            "complete": "Complete cases",
            "started_in": "Case started in range",
        }.get(self.mode, self.mode)
        return f"{s} s/d {e} ({mode_label})"

    def _compute_in_range(self, frame: pd.DataFrame) -> pd.Series:
        use_naive = (
            self.use_original_tz
            and config.ORIGINAL_TIMESTAMP in frame.columns
            and not self._start_has_tz
            and not self._end_has_tz
        )
        if use_naive:
            ts = pd.to_datetime(frame[config.ORIGINAL_TIMESTAMP], errors="coerce")
            start_bound = self._start_naive
            end_bound = self._end_naive
        else:
            ts = pd.to_datetime(frame[config.TIMESTAMP], utc=True, errors="coerce")
            start_bound = self.start_date
            end_bound = self.end_date

        in_range = pd.Series(True, index=frame.index)
        if start_bound is not None:
            in_range &= ts >= start_bound
        if end_bound is not None:
            in_range &= ts <= end_bound
        return in_range

    def apply(self, df: pd.DataFrame) -> pd.DataFrame:
        if df.empty or config.TIMESTAMP not in df.columns:
            return df.copy()

        in_range = self._compute_in_range(df)

        if self.mode == "trim":
            # Keep only events that fall strictly within the time range
            return df.loc[in_range].copy()

        if config.CASE_ID not in df.columns:
            return df.loc[in_range].copy()

        if self.mode == "started_in":
            work = df.copy()
            if config.ORDER not in work.columns:
                work[config.ORDER] = range(len(work))
            work["_temp_ts"] = pd.to_datetime(
                work[config.TIMESTAMP], errors="coerce", utc=True
            )
            work = work.sort_values(
                [config.CASE_ID, "_temp_ts", config.ORDER], kind="mergesort"
            )
            first_events = work.groupby(config.CASE_ID, sort=False).head(1)
            first_in_range = self._compute_in_range(first_events)
            qualifying_cases = (
                first_events.loc[first_in_range, config.CASE_ID].dropna().unique()
            )
            return df[df[config.CASE_ID].isin(qualifying_cases)].copy()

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
            "use_original_tz": self.use_original_tz,
        })
        return d
