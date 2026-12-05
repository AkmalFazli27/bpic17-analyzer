from __future__ import annotations

from collections.abc import Collection
from dataclasses import dataclass

from bpic17.config import ACTIVITY, CASE_ID, TIMESTAMP


@dataclass(frozen=True)
class ColumnMapping:
    """Source columns for the three required event-log fields."""

    case_id: str = CASE_ID
    activity: str = ACTIVITY
    timestamp: str = TIMESTAMP

    def items(self) -> tuple[tuple[str, str], ...]:
        return (
            (CASE_ID, self.case_id),
            (ACTIVITY, self.activity),
            (TIMESTAMP, self.timestamp),
        )

    def validate(self, columns: Collection[str]) -> None:
        selected = tuple(source for _, source in self.items())
        missing = [column for column in selected if column not in columns]
        if missing:
            raise ValueError("Kolom wajib tidak ditemukan: " + ", ".join(missing))
        if len(set(selected)) != len(selected):
            raise ValueError("Case ID, aktivitas, dan timestamp harus memakai kolom berbeda.")


class ColumnMappingError(ValueError):
    """A readable XES log whose required fields need a different mapping."""

    def __init__(self, reason: str, columns: tuple[str, ...], mapping: ColumnMapping):
        super().__init__(reason)
        self.columns = columns
        self.mapping = mapping
