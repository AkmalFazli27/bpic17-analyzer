from __future__ import annotations

import pandas as pd

from bpic17.analysis.bpic17_case_study import ACT_O_ACCEPTED, ACT_O_CANCELLED, ACT_O_REFUSED
from bpic17.analysis.ex_11_7_abc import run_abc, run_abc_for_activity
from bpic17.analysis.ex_11_7_de import run_de, run_de_for_activities
from bpic17.models import AnalysisResult


def run_11_7(df: pd.DataFrame) -> list[AnalysisResult]:
    """Run Exercise 11.7 with the BPIC17 study case defaults."""
    return run_abc(df) + run_de(df)


def run_11_7_for_activities(
    df: pd.DataFrame,
    *,
    accepted: str = ACT_O_ACCEPTED,
    refused: str = ACT_O_REFUSED,
    cancelled: str = ACT_O_CANCELLED,
) -> list[AnalysisResult]:
    """Gabungkan jawaban 11.7 A-C (A2) dan 11.7 D-E (A3) tanpa duplikasi logika."""
    return run_abc_for_activity(df, accepted=accepted) + run_de_for_activities(
        df, refused=refused, cancelled=cancelled
    )
