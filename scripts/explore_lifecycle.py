"""Eksplorasi lifecycle BPIC17 untuk Exercise 11.15 (Anggota 4).

Script ini mencetak bukti dari data, bukan angka acuan:

1. nilai unik ``lifecycle:transition`` beserta jumlah event;
2. aktivitas yang namanya mengandung "assess";
3. jumlah event per lifecycle untuk ``W_Assess Potential Fraud``;
4. case dengan minimal dua complete occurrence (aturan 11.15) dan trace
   contohnya;
5. perbandingan opsional dengan export event Disco di
   ``exports/filter_ex1115.csv``.

Loader A1 dipakai bila sudah tersedia; selama masih stub, script fallback ke
PM4Py dan menormalkan DataFrame ke kontrak A1.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO))

from bpic17 import config  # noqa: E402
from bpic17.core.filters import get_complete_occurrences  # noqa: E402
from bpic17.core.loader import load_xes  # noqa: E402
from scripts.analyze_a2_ex117_abc import _normalize_contract  # noqa: E402

DATASET_CANDIDATES = [
    REPO / "datasets" / "BPI Challenge 2017.xes.gz",
    REPO / "data" / "BPI Challenge 2017.xes",
    REPO / "data" / "BPIC17.xes",
]
DEFAULT_DISCO_EXPORT = REPO / "exports" / "filter_ex1115.csv"
TARGET_ACTIVITY = config.ACT_W_FRAUD
MIN_OCCURRENCES = 2


def _resolve_dataset(path: Path | None) -> Path:
    if path is not None:
        if not path.exists():
            raise SystemExit(f"Dataset tidak ditemukan: {path}")
        return path

    for candidate in DATASET_CANDIDATES:
        if candidate.exists():
            return candidate

    raise SystemExit(
        "Dataset tidak ditemukan. Letakkan di salah satu path berikut:\n"
        + "\n".join(f"- {candidate}" for candidate in DATASET_CANDIDATES)
    )


def _load(path: Path) -> pd.DataFrame:
    try:
        df, _ = load_xes(str(path))
        print("Loader: load_xes A1")
    except NotImplementedError:
        try:
            import pm4py
        except ImportError as exc:
            raise SystemExit(
                "load_xes A1 masih stub dan PM4Py belum terpasang. Jalankan: "
                "pip install -r requirements.txt"
            ) from exc

        print("Loader: fallback PM4Py (load_xes A1 masih stub)")
        log = pm4py.read_xes(str(path))
        df = (
            log.copy()
            if isinstance(log, pd.DataFrame)
            else pm4py.convert_to_dataframe(log)
        )

    normalized, _ = _normalize_contract(df)
    return normalized


def _normalized(series: pd.Series) -> pd.Series:
    return series.astype("string").str.strip().str.casefold()


def _target_mask(df: pd.DataFrame) -> pd.Series:
    return _normalized(df[config.ACTIVITY]).eq(
        TARGET_ACTIVITY.strip().casefold()
    ).fillna(False)


def _print_lifecycle_values(df: pd.DataFrame) -> None:
    print("\n== Nilai lifecycle:transition ==")
    if config.LIFECYCLE not in df.columns:
        print("Kolom lifecycle:transition tidak ditemukan.")
        return

    counts = (
        df[config.LIFECYCLE]
        .astype("string")
        .str.strip()
        .value_counts(dropna=False)
    )
    print(counts.to_string())


def _print_assess_activities(df: pd.DataFrame) -> None:
    print("\n== Aktivitas yang mengandung 'assess' ==")
    activities = df[config.ACTIVITY].astype("string").str.strip()
    mask = activities.str.contains("assess", case=False, na=False)
    counts = activities.loc[mask].value_counts()
    if counts.empty:
        print("Tidak ada aktivitas yang mengandung 'assess'.")
        return
    print(counts.to_string())


def _print_target_lifecycle(df: pd.DataFrame) -> None:
    print(f"\n== Lifecycle untuk {TARGET_ACTIVITY!r} ==")
    target = df.loc[_target_mask(df)]
    print(f"Event aktivitas target: {len(target):,}")

    if config.LIFECYCLE not in df.columns:
        print("Kolom lifecycle tidak ada; semua event target dianggap complete.")
        return

    counts = (
        target[config.LIFECYCLE]
        .astype("string")
        .str.strip()
        .value_counts(dropna=False)
    )
    if counts.empty:
        print("Tidak ada event aktivitas target.")
        return
    print(counts.to_string())


def _trace_table(df: pd.DataFrame, case_id: str) -> pd.DataFrame:
    work = df.copy()
    if config.ORDER not in work.columns:
        work[config.ORDER] = range(len(work))
    work = work.sort_values(
        [config.CASE_ID, config.TIMESTAMP, config.ORDER],
        kind="mergesort",
    )
    trace = work.loc[work[config.CASE_ID] == case_id].copy()
    trace["position"] = range(len(trace))

    is_target = _normalized(trace[config.ACTIVITY]).eq(
        TARGET_ACTIVITY.strip().casefold()
    ).fillna(False)
    if config.LIFECYCLE in trace.columns:
        is_complete = _normalized(trace[config.LIFECYCLE]).eq("complete")
    else:
        is_complete = True
    trace["bukti"] = ""
    trace.loc[is_target & is_complete, "bukti"] = "complete target"

    columns = [
        "position",
        config.TIMESTAMP,
        config.ACTIVITY,
        config.LIFECYCLE if config.LIFECYCLE in trace.columns else None,
        config.RESOURCE if config.RESOURCE in trace.columns else None,
        "bukti",
    ]
    columns = [column for column in columns if column is not None]
    return trace.loc[:, columns].reset_index(drop=True)


def _print_complete_cases(df: pd.DataFrame, samples: int) -> set[str]:
    print(f"\n== Case dengan >= {MIN_OCCURRENCES} complete occurrence ==")
    complete = get_complete_occurrences(df, TARGET_ACTIVITY)
    counts = complete.groupby(config.CASE_ID, sort=False).size()
    passing = counts.loc[counts >= MIN_OCCURRENCES]

    print(f"Jumlah case lolos: {len(passing)}")
    print(passing.to_string())

    for case_id in passing.index[: max(samples, 0)]:
        print(f"\n-- Trace contoh: {case_id} --")
        table = _trace_table(df, case_id)
        print(table.to_string(index=False))

    return set(passing.index)


def _print_disco_comparison(
    actual_ids: set[str],
    export_path: Path,
) -> None:
    print(f"\n== Perbandingan dengan export Disco: {export_path} ==")
    if not export_path.exists():
        print("Export Disco tidak tersedia; perbandingan dilewati.")
        return

    df = pd.read_csv(export_path, encoding="utf-8-sig")
    activities = _normalized(df["Activity"])
    target = df.loc[activities.eq(TARGET_ACTIVITY.strip().casefold())]
    counts = target.groupby("Case ID").size()
    expected_ids = set(counts.loc[counts >= MIN_OCCURRENCES].index)

    missing = sorted(expected_ids - actual_ids)
    extra = sorted(actual_ids - expected_ids)

    print(f"Case di export Disco: {len(expected_ids)}")
    print(f"Case di aplikasi    : {len(actual_ids)}")
    print(f"Hanya di Disco      : {missing or 'tidak ada'}")
    print(f"Hanya di aplikasi   : {extra or 'tidak ada'}")
    if config.LIFECYCLE in df.columns:
        print(
            "Lifecycle di export : "
            + ", ".join(
                sorted(
                    df[config.LIFECYCLE].dropna().astype(str).unique()
                )
            )
        )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Eksplorasi lifecycle BPIC17 untuk Exercise 11.15",
    )
    parser.add_argument(
        "dataset",
        nargs="?",
        type=Path,
        default=None,
        help="Path file XES/XES.gz BPIC17.",
    )
    parser.add_argument(
        "--disco-export",
        type=Path,
        default=DEFAULT_DISCO_EXPORT,
        help="Export event Disco untuk perbandingan opsional.",
    )
    parser.add_argument(
        "--samples",
        type=int,
        default=3,
        help="Jumlah trace case contoh yang dicetak.",
    )
    args = parser.parse_args(argv)

    dataset = _resolve_dataset(args.dataset)
    df = _load(dataset)

    print(f"Dataset: {dataset}")
    print(f"Event  : {len(df):,}")
    print(f"Case   : {df[config.CASE_ID].nunique():,}")

    _print_lifecycle_values(df)
    _print_assess_activities(df)
    _print_target_lifecycle(df)
    passing_ids = _print_complete_cases(df, args.samples)
    _print_disco_comparison(passing_ids, args.disco_export)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
