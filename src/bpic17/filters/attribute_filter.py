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
        operator: str,  # "equals", "not_equals", "contains", "starts_with", "between"
        value: str,
        mode: str = "case",  # "case", "event", or "exclude_case"
        value_max: str | None = None,
        filter_id: str | None = None,
    ) -> None:
        super().__init__(filter_id=filter_id)
        self.attribute = str(attribute)
        self.operator = str(operator).lower().strip()
        self.value = str(value)
        self.value_max = str(value_max).strip() if value_max is not None and str(value_max).strip() != "" else None
        self.mode = str(mode).lower().strip()

        self._min_num: float | None = None
        self._max_num: float | None = None
        if self.operator == "between":
            if self.value.strip() == "" or self.value_max is None:
                raise ValueError(
                    "Operator 'between' membutuhkan nilai minimum dan maksimum."
                )
            try:
                self._min_num = float(self.value.strip())
                self._max_num = float(self.value_max)
            except (TypeError, ValueError) as exc:
                raise ValueError(
                    "Nilai minimum dan maksimum untuk 'between' harus berupa angka."
                ) from exc
            if self._min_num > self._max_num:
                raise ValueError(
                    "Nilai minimum tidak boleh lebih besar dari nilai maksimum."
                )

    @property
    def name(self) -> str:
        return "Attribute Filter"

    @property
    def description(self) -> str:
        mode_text = {
            "case": "Case-level",
            "event": "Event-level",
            "exclude_case": "Case-level Exclude",
        }.get(self.mode, self.mode)
        if self.operator == "between":
            return f"{self.attribute} between [{self.value}, {self.value_max}] ({mode_text})"
        op_text = {
            "equals": "==",
            "not_equals": "!=",
            "contains": "contains",
            "starts_with": "starts with",
        }.get(self.operator, self.operator)
        return f"{self.attribute} {op_text} '{self.value}' ({mode_text})"

    def apply(self, df: pd.DataFrame) -> pd.DataFrame:
        if df.empty or self.attribute not in df.columns:
            return df.copy()

        if self.operator == "between":
            num = pd.to_numeric(df[self.attribute], errors="coerce")
            mask = num.notna() & (num >= self._min_num) & (num <= self._max_num)
        else:
            series = df[self.attribute].astype("string").fillna("")
            target = self.value.strip().casefold()
            series_clean = series.str.strip().str.casefold()

            if self.operator == "equals":
                mask = series_clean.eq(target)
            elif self.operator == "not_equals":
                mask = ~series_clean.eq(target)
            elif self.operator == "contains":
                mask = series_clean.str.contains(target, regex=False)
            elif self.operator == "starts_with":
                mask = series_clean.str.startswith(target)
            else:
                mask = series_clean.eq(target)

        if self.mode == "exclude_case":
            if config.CASE_ID not in df.columns:
                return df.loc[~mask].copy()
            matching_cases = df.loc[mask, config.CASE_ID].dropna().unique()
            return df[~df[config.CASE_ID].isin(matching_cases)].copy()
        if self.mode == "case":
            if config.CASE_ID not in df.columns:
                return df.loc[mask].copy()
            matching_cases = df.loc[mask, config.CASE_ID].dropna().unique()
            return df[df[config.CASE_ID].isin(matching_cases)].copy()
        return df.loc[mask].copy()

    def to_dict(self) -> dict:
        d = super().to_dict()
        d.update({
            "attribute": self.attribute,
            "operator": self.operator,
            "value": self.value,
            "value_max": self.value_max,
            "mode": self.mode,
        })
        return d
