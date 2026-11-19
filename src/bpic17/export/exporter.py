from __future__ import annotations

from bpic17.models import AnalysisResult


def export_summary(results: list[AnalysisResult], path: str) -> None:
    # TODO A3: CSV ringkasan semua hasil.
    raise NotImplementedError("export_summary belum diimplementasikan oleh A3")


def export_cases(result: AnalysisResult, path: str, include_evidence: bool = False) -> None:
    # TODO A3: CSV case ID dan evidence opsional.
    raise NotImplementedError("export_cases belum diimplementasikan oleh A3")
