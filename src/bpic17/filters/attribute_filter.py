"""Attribute Filter for event-level or case-level attribute selection."""
from __future__ import annotations

import pandas as pd
from bpic17 import config
from bpic17.filters.base import BaseFilter


class AttributeFilter(BaseFilter):
    """Filters event logs based on attribute values with various operators."""

    def __init__(
        self,
        attribute: str,
        operator: str,  # "equals", "not_equals", "contains"
        value: str,
        mode: str = "case",  # "case" (retain matching cases) or "event" (retain matching events)
        filter_id: str | None = None,
    ) -> None:
        super().__init__(filter_id=filter_id)
        self.attribute = str(attribute)
        self.operator = str(operator).lower().strip()
        self.value = str(value)
        self.mode = str(mode).lower().strip()

    @property
    def name(self) -> str:
        return "Attribute Filter"

    @property
    def description(self) -> str:
        op_text = {
            "equals": "==",
            "not_equals": "!=",
            "contains": "contains",
        }.get(self.operator, self.operator)
        mode_text = "Case-level" if self.mode == "case" else "Event-level"
        return f"{self.attribute} {op_text} '{self.value}' ({mode_text})"

    def apply(self, df: pd.DataFrame) -> pd.DataFrame:
        if df.empty or self.attribute not in df.columns:
            return df.copy()

        series = df[self.attribute].astype("string").fillna("")
        target = self.value.strip().casefold()
        series_clean = series.str.strip().str.casefold()

        if self.operator == "equals":
            mask = series_clean.eq(target)
        elif self.operator == "not_equals":
            mask = ~series_clean.eq(target)
        elif self.operator == "contains":
            mask = series_clean.str.contains(target, regex=False)
        else:
            mask = series_clean.eq(target)

        if self.mode == "case":
            if config.CASE_ID not in df.columns:
                return df.loc[mask].copy()
            matching_cases = df.loc[mask, config.CASE_ID].dropna().unique()
            return df[df[config.CASE_ID].isin(matching_cases)].copy()
        else:
            return df.loc[mask].copy()

    def to_dict(self) -> dict:
        d = super().to_dict()
        d.update({
            "attribute": self.attribute,
            "operator": self.operator,
            "value": self.value,
            "mode": self.mode,
        })
        return d
