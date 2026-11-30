"""Follower Filter for directly-follows or eventually-follows relationships."""
from __future__ import annotations

import pandas as pd
from bpic17 import config
from bpic17.filters.base import BaseFilter


class FollowerFilter(BaseFilter):
    """Filters cases containing directly-follows or eventually-follows activity pairs."""

    def __init__(
        self,
        activity_a: str,
        activity_b: str,
        relation: str = "directly_follows",  # "directly_follows" or "eventually_follows"
        mode: str = "include",  # "include" (cases having relation) or "exclude" (cases without relation)
        filter_id: str | None = None,
    ) -> None:
        super().__init__(filter_id=filter_id)
        self.activity_a = str(activity_a).strip()
        self.activity_b = str(activity_b).strip()
        self.relation = str(relation).lower().strip()
        self.mode = str(mode).lower().strip()

    @property
    def name(self) -> str:
        return "Follower Filter"

    @property
    def description(self) -> str:
        rel_symbol = "->" if self.relation == "directly_follows" else "~>"
        action = "Include" if self.mode == "include" else "Exclude"
        return f"{action}: '{self.activity_a}' {rel_symbol} '{self.activity_b}'"

    def apply(self, df: pd.DataFrame) -> pd.DataFrame:
        if df.empty or config.CASE_ID not in df.columns or config.ACTIVITY not in df.columns:
            return df.copy()

        work = df.copy()
        if config.ORDER not in work.columns:
            work[config.ORDER] = range(len(work))

        sort_cols = [config.CASE_ID]
        if config.TIMESTAMP in work.columns:
            work["_temp_ts"] = pd.to_datetime(work[config.TIMESTAMP], errors="coerce", utc=True)
            sort_cols.extend(["_temp_ts", config.ORDER])
        else:
            sort_cols.append(config.ORDER)

        work = work.sort_values(sort_cols, kind="mergesort").reset_index(drop=True)
        act_clean = work[config.ACTIVITY].astype("string").str.strip().str.casefold()
        target_a = self.activity_a.casefold()
        target_b = self.activity_b.casefold()

        all_cases = set(work[config.CASE_ID].dropna().unique())

        if self.relation == "directly_follows":
            work["_act"] = act_clean
            work["_next_act"] = work.groupby(config.CASE_ID, sort=False)["_act"].shift(-1)
            pair_mask = work["_act"].eq(target_a) & work["_next_act"].eq(target_b)
            matching_cases = set(work.loc[pair_mask, config.CASE_ID].dropna().unique())
        else:
            # eventually_follows: A must occur before B in the trace
            work["_is_a"] = act_clean.eq(target_a)
            work["_is_b"] = act_clean.eq(target_b)

            work["_idx"] = work.index
            # Find earliest occurrence of A and latest occurrence of B per case
            first_a = (
                work[work["_is_a"]]
                .groupby(config.CASE_ID, sort=False)["_idx"]
                .min()
            )
            last_b = (
                work[work["_is_b"]]
                .groupby(config.CASE_ID, sort=False)["_idx"]
                .max()
            )

            common_cases = first_a.index.intersection(last_b.index)
            valid_cases = common_cases[first_a.loc[common_cases] < last_b.loc[common_cases]]
            matching_cases = set(valid_cases)

        if self.mode == "exclude":
            target_cases = all_cases - matching_cases
        else:
            target_cases = matching_cases

        return df[df[config.CASE_ID].isin(target_cases)].copy()

    def to_dict(self) -> dict:
        d = super().to_dict()
        d.update({
            "activity_a": self.activity_a,
            "activity_b": self.activity_b,
            "relation": self.relation,
            "mode": self.mode,
        })
        return d
