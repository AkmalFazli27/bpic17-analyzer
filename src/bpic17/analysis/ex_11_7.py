from __future__ import annotations

import pandas as pd

from bpic17.analysis.ex_11_7_abc import run_abc
from bpic17.analysis.ex_11_7_de import run_de
from bpic17.models import AnalysisResult


def run_11_7(df: pd.DataFrame) -> list[AnalysisResult]:
    """Gabungkan jawaban 11.7 A-C (A2) dan 11.7 D-E (A3) tanpa duplikasi logika."""
    return run_abc(df) + run_de(df)
