"""Centralized Filter Engine coordinating chained process mining filters."""
from __future__ import annotations

from dataclasses import dataclass, field
import pandas as pd

from bpic17 import config
from bpic17.filters.base import BaseFilter, FilterSummary


@dataclass
class EngineResult:
    """Overall result of running the filter engine pipeline."""
    filtered_df: pd.DataFrame
    initial_cases: int
    initial_events: int
    final_cases: int
    final_events: int
    step_summaries: list[FilterSummary] = field(default_factory=list)

    @property
    def case_retention_pct(self) -> float:
        if self.initial_cases == 0:
            return 0.0
        return round((self.final_cases / self.initial_cases) * 100, 2)

    @property
    def event_retention_pct(self) -> float:
        if self.initial_events == 0:
            return 0.0
        return round((self.final_events / self.initial_events) * 100, 2)


class FilterEngine:
    """Coordinates and executes an ordered pipeline of process filters."""

    def __init__(self, filters: list[BaseFilter] | None = None) -> None:
        self._filters: list[BaseFilter] = list(filters) if filters is not None else []

    @property
    def filters(self) -> list[BaseFilter]:
        return list(self._filters)

    def add_filter(self, filter_obj: BaseFilter) -> None:
        """Add a new filter to the end of the pipeline."""
        self._filters.append(filter_obj)

    def remove_filter(self, filter_id_or_index: str | int) -> bool:
        """Remove a filter by its ID string or zero-based integer index."""
        if isinstance(filter_id_or_index, int):
            if 0 <= filter_id_or_index < len(self._filters):
                self._filters.pop(filter_id_or_index)
                return True
            return False

        target_id = str(filter_id_or_index)
        for i, f in enumerate(self._filters):
            if f.id == target_id:
                self._filters.pop(i)
                return True
        return False

    def clear_filters(self) -> None:
        """Remove all active filters from the engine."""
        self._filters.clear()

    def count_cases_and_events(self, df: pd.DataFrame) -> tuple[int, int]:
        """Safely count distinct cases and total events in a dataframe."""
        if df.empty:
            return 0, 0
        n_events = len(df)
        n_cases = (
            int(df[config.CASE_ID].dropna().nunique())
            if config.CASE_ID in df.columns
            else 0
        )
        return n_cases, n_events

    def apply(self, df: pd.DataFrame) -> EngineResult:
        """Apply all filters in sequence (AND combination) non-destructively.

        Parameters
        ----------
        df: pd.DataFrame
            Original, unmodified event log DataFrame.

        Returns
        -------
        EngineResult
            Filtered DataFrame along with step-by-step audit summaries.
        """
        init_cases, init_events = self.count_cases_and_events(df)
        if not self._filters or df.empty:
            return EngineResult(
                filtered_df=df.copy(),
                initial_cases=init_cases,
                initial_events=init_events,
                final_cases=init_cases,
                final_events=init_events,
                step_summaries=[],
            )

        current_df = df.copy()
        step_summaries: list[FilterSummary] = []

        for f in self._filters:
            in_cases, in_events = self.count_cases_and_events(current_df)
            current_df = f.apply(current_df)
            out_cases, out_events = self.count_cases_and_events(current_df)

            summary = FilterSummary(
                filter_id=f.id,
                filter_name=f.name,
                description=f.description,
                input_cases=in_cases,
                input_events=in_events,
                output_cases=out_cases,
                output_events=out_events,
            )
            step_summaries.append(summary)

        final_cases, final_events = self.count_cases_and_events(current_df)

        return EngineResult(
            filtered_df=current_df,
            initial_cases=init_cases,
            initial_events=init_events,
            final_cases=final_cases,
            final_events=final_events,
            step_summaries=step_summaries,
        )
