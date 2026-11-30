"""Base abstractions and data structures for process mining filter engine."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
import uuid
import pandas as pd

from bpic17 import config


@dataclass(frozen=True)
class FilterSummary:
    """Summary of cases and events before and after a filter step."""
    filter_id: str
    filter_name: str
    description: str
    input_cases: int
    input_events: int
    output_cases: int
    output_events: int

    @property
    def case_retention_pct(self) -> float:
        if self.input_cases == 0:
            return 0.0
        return round((self.output_cases / self.input_cases) * 100, 2)

    @property
    def event_retention_pct(self) -> float:
        if self.input_events == 0:
            return 0.0
        return round((self.output_events / self.input_events) * 100, 2)


class BaseFilter(ABC):
    """Abstract base class for all process event log filters."""

    def __init__(self, filter_id: str | None = None) -> None:
        self.id = filter_id or str(uuid.uuid4())[:8]

    @property
    @abstractmethod
    def name(self) -> str:
        """User-friendly name of the filter type."""

    @property
    @abstractmethod
    def description(self) -> str:
        """Readable description of the filter configuration."""

    @abstractmethod
    def apply(self, df: pd.DataFrame) -> pd.DataFrame:
        """Apply the filter non-destructively to the DataFrame.

        Parameters
        ----------
        df: pd.DataFrame
            The input event log DataFrame. Must not be mutated in-place.

        Returns
        -------
        pd.DataFrame
            A new filtered DataFrame with original columns preserved.
        """

    def describe(self) -> str:
        return f"[{self.name}] {self.description}"

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
        }
