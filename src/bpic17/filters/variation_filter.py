"""Variation Filter for trace variant identification and filtering."""
from __future__ import annotations

from dataclasses import dataclass
import pandas as pd
from bpic17 import config
from bpic17.filters.base import BaseFilter


@dataclass
class VariantInfo:
    """Information about a single trace variant pattern."""
    variant_id: int
    activities: tuple[str, ...]
    case_count: int
    case_pct: float
    description: str

    def format_pattern(self, max_items: int = 5) -> str:
        if len(self.activities) <= max_items:
            return " -> ".join(self.activities)
        head = " -> ".join(self.activities[:max_items])
        return f"{head} -> ... (+{len(self.activities) - max_items} lagi)"


def extract_variants(df: pd.DataFrame) -> tuple[dict[str, int], list[VariantInfo]]:
    """Extract and rank all trace variants from an event log.

    Returns
    -------
    tuple[dict[str, int], list[VariantInfo]]
        - Mapping from case_id to variant_id
        - Sorted list of VariantInfo objects from highest to lowest frequency
    """
    if df.empty or config.CASE_ID not in df.columns or config.ACTIVITY not in df.columns:
        return {}, []

    work = df.copy()
    if config.ORDER not in work.columns:
        work[config.ORDER] = range(len(work))

    sort_cols = [config.CASE_ID]
    if config.TIMESTAMP in work.columns:
        work["_temp_ts"] = pd.to_datetime(work[config.TIMESTAMP], errors="coerce", utc=True)
        sort_cols.extend(["_temp_ts", config.ORDER])
    else:
        sort_cols.append(config.ORDER)

    work = work.sort_values(sort_cols, kind="mergesort")
    work[config.ACTIVITY] = work[config.ACTIVITY].astype("string").str.strip().fillna("-")

    # Group activities per case as tuple
    case_traces = work.groupby(config.CASE_ID, sort=False)[config.ACTIVITY].apply(tuple)
    total_cases = len(case_traces)
    if total_cases == 0:
        return {}, []

    # Count pattern frequencies
    pattern_counts = case_traces.value_counts()

    case_to_variant: dict[str, int] = {}
    pattern_to_id: dict[tuple[str, ...], int] = {}
    variant_list: list[VariantInfo] = []

    for v_id, (pattern, count) in enumerate(pattern_counts.items(), start=1):
        pattern_to_id[pattern] = v_id
        pct = round((count / total_cases) * 100, 2)
        v_info = VariantInfo(
            variant_id=v_id,
            activities=pattern,
            case_count=count,
            case_pct=pct,
            description=f"Varian #{v_id} ({count:,} case, {pct:.1f}%)",
        )
        variant_list.append(v_info)

    for c_id, pattern in case_traces.items():
        case_to_variant[str(c_id)] = pattern_to_id[pattern]

    return case_to_variant, variant_list


class VariationFilter(BaseFilter):
    """Filters cases based on trace variant selection."""

    def __init__(
        self,
        selected_variant_ids: list[int] | set[int],
        mode: str = "include",  # "include" or "exclude"
        filter_id: str | None = None,
    ) -> None:
        super().__init__(filter_id=filter_id)
        self.selected_variant_ids = set(int(v) for v in selected_variant_ids)
        self.mode = str(mode).lower().strip()

    @property
    def name(self) -> str:
        return "Variation Filter"

    @property
    def description(self) -> str:
        sorted_ids = sorted(self.selected_variant_ids)
        if len(sorted_ids) <= 4:
            ids_str = ", ".join(f"#{i}" for i in sorted_ids)
        else:
            ids_str = ", ".join(f"#{i}" for i in sorted_ids[:4]) + f", ... (+{len(sorted_ids)-4} lagi)"
        action = "Include" if self.mode == "include" else "Exclude"
        return f"{action} Varian: [{ids_str}]"

    def apply(self, df: pd.DataFrame) -> pd.DataFrame:
        if df.empty or config.CASE_ID not in df.columns or not self.selected_variant_ids:
            return df.copy()

        case_to_variant, _ = extract_variants(df)
        all_cases = set(df[config.CASE_ID].dropna().unique())

        matching_cases = {
            c_id for c_id, v_id in case_to_variant.items()
            if v_id in self.selected_variant_ids
        }

        if self.mode == "exclude":
            target_cases = all_cases - matching_cases
        else:
            target_cases = matching_cases

        return df[df[config.CASE_ID].isin(target_cases)].copy()

    def to_dict(self) -> dict:
        d = super().to_dict()
        d.update({
            "selected_variant_ids": sorted(self.selected_variant_ids),
            "mode": self.mode,
        })
        return d
