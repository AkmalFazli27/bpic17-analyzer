from __future__ import annotations

import pandas as pd

from bpic17.core.filters_contains import filter_contains
from bpic17.core.filters_endpoint import filter_endpoint

__all__ = ["get_complete_occurrences", "filter_contains", "filter_endpoint"]


def get_complete_occurrences(df: pd.DataFrame, activity: str) -> pd.DataFrame:
    # TODO A4: event activity dengan lifecycle complete.
    raise NotImplementedError("get_complete_occurrences belum diimplementasikan oleh A4")
