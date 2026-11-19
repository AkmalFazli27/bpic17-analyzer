from __future__ import annotations

import pandas as pd

from bpic17.models import AnalysisResult


def get_case_events(df: pd.DataFrame, case_id: str) -> pd.DataFrame:
    # TODO A3: event satu case, urut timestamp/_order.
    raise NotImplementedError("get_case_events belum diimplementasikan oleh A3")


def search_cases(case_ids: list[str], query: str) -> list[str]:
    # TODO A3: substring case-insensitive.
    raise NotImplementedError("search_cases belum diimplementasikan oleh A3")


def case_memberships(df: pd.DataFrame, case_id: str, results: list[AnalysisResult]) -> list[str]:
    # TODO A3: daftar kode analisis yang memuat case.
    raise NotImplementedError("case_memberships belum diimplementasikan oleh A3")
