from __future__ import annotations

from pathlib import Path

import pandas as pd

from bpic17.models import AnalysisResult

SUMMARY_COLUMNS = [
    "code",
    "title",
    "rule",
    "n_cases",
    "denominator",
    "percentage",
    "mean_cycle_days",
    "notes",
]

CASE_COLUMNS = [
    "case_id",
    "code",
    "rule",
    "n_cases",
    "denominator",
]


def _ensure_parent(path: str | Path) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)


def _notes_text(notes: list[str] | None) -> str:
    return " | ".join(notes or [])


def export_summary(results: list[AnalysisResult], path: str) -> None:
    """Simpan ringkasan semua ``AnalysisResult`` ke CSV.

    Kolom yang ditulis: code, title, rule, n_cases, denominator, percentage,
    mean_cycle_days, dan notes. File memakai ``utf-8-sig`` agar terbuka benar
    di Excel.
    """
    rows = [
        {
            "code": result.code,
            "title": result.title,
            "rule": result.rule,
            "n_cases": result.n_cases,
            "denominator": result.denominator,
            "percentage": result.percentage,
            "mean_cycle_days": result.mean_cycle_days,
            "notes": _notes_text(result.notes),
        }
        for result in results
    ]
    frame = pd.DataFrame(rows, columns=SUMMARY_COLUMNS)

    _ensure_parent(path)
    frame.to_csv(path, index=False, encoding="utf-8-sig")


def export_cases(
    result: AnalysisResult,
    path: str,
    include_evidence: bool = False,
) -> None:
    """Simpan daftar case ID terpilih ke CSV.

    Kolom minimal: case_id, code, rule, n_cases, denominator. Jika
    ``include_evidence=True`` dan evidence tersedia, kolom evidence
    (activity, timestamp, lifecycle, resource, position, role) ikut ditulis
    dan digabung berdasarkan ``case_id``.
    """
    frame = pd.DataFrame(
        {"case_id": pd.Series(result.case_ids, dtype="object")}
    )
    frame["code"] = result.code
    frame["rule"] = result.rule
    frame["n_cases"] = result.n_cases
    frame["denominator"] = result.denominator
    frame = frame.loc[:, CASE_COLUMNS]

    if (
        include_evidence
        and result.evidence is not None
        and not result.evidence.empty
        and "case_id" in result.evidence.columns
    ):
        frame = frame.merge(
            result.evidence.copy(),
            on="case_id",
            how="left",
        )

    _ensure_parent(path)
    frame.to_csv(path, index=False, encoding="utf-8-sig")
