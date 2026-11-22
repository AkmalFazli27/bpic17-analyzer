"""Demo backend A1-A4 BPIC17 Analyzer.

Script ini adalah demo harness untuk presentasi progress, bukan pengganti GUI
dan bukan modul produksi. Semua angka dihitung dari log yang dimuat; tidak ada
jawaban yang di-hard-code.

Alur:
1. Muat dataset ``.xes`` lewat ``load_xes`` A1, atau ``.xes.gz`` lewat PM4Py
   lalu normalisasi ke kontrak DataFrame A1.
2. Tampilkan overview.
3. Jalankan ``run_11_7`` (A-E), ``run_11_15``, dan ``run_11_22``.
4. Pilih case bukti dari hasil analisis, lalu tampilkan trace lewat Case
   Explorer.
5. Ekspor summary dan daftar case ke CSV ``utf-8-sig``.
"""

from __future__ import annotations

import argparse
import importlib
import math
import platform
import sys
import textwrap
import time
from pathlib import Path
from typing import Callable, Iterable, TypeVar

import pandas as pd

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO))

from bpic17 import config  # noqa: E402
from bpic17.analysis.ex_11_7 import run_11_7  # noqa: E402
from bpic17.analysis.ex_11_15 import run_11_15  # noqa: E402
from bpic17.analysis.ex_11_22 import run_11_22  # noqa: E402
from bpic17.core.loader import load_xes, validate_log  # noqa: E402
from bpic17.core.overview import build_overview  # noqa: E402
from bpic17.explorer.case_detail import (  # noqa: E402
    case_memberships,
    get_case_events,
)
from bpic17.export.exporter import export_cases, export_summary  # noqa: E402
from bpic17.models import AnalysisResult, LogInfo  # noqa: E402

DEFAULT_DATASETS = [
    REPO / "datasets" / "BPI Challenge 2017.xes.gz",
    REPO / "data" / "BPI Challenge 2017.xes",
    REPO / "data" / "BPI Challenge 2017.xes.gz",
    REPO / "data" / "BPIC17.xes",
]
DEFAULT_OUTPUT_DIR = REPO / "exports" / "demo"
FILTER_CODES = {"11.7-C", "11.7-D", "11.7-E", "11.15", "11.22"}
ALL_SECTIONS = (
    "load",
    "overview",
    "11.7",
    "11.15",
    "11.22",
    "cases",
    "export",
    "versions",
)

T = TypeVar("T")


def _run_timed(label: str, fn: Callable[[], T]) -> T:
    print(f"\nMenjalankan {label}...")
    started = time.perf_counter()
    result = fn()
    elapsed = time.perf_counter() - started
    print(f"{label} selesai dalam {elapsed:.2f} detik.")
    return result


def _section(title: str) -> None:
    print()
    print("=" * 78)
    print(title)
    print("=" * 78)


def _subsection(title: str) -> None:
    print()
    print(f"--- {title} ---")


def _print_header() -> None:
    print("=" * 78)
    print("DEMO BACKEND BPIC17 ANALYZER (A1-A4)")
    print("Demo progress, bukan demo final.")
    print("GUI dan Exercise 11.18 belum termasuk dalam demo ini.")
    print("=" * 78)


def _fmt_int(value: object) -> str:
    if value is None:
        return "-"
    try:
        return f"{int(value):,}"
    except (TypeError, ValueError):
        return str(value)


def _fmt_pct(value: float | None) -> str:
    if value is None:
        return "-"
    number = float(value)
    if not math.isfinite(number):
        return "-"
    return f"{number:.2f}%"


def _fmt_days(value: float | None) -> str:
    if value is None:
        return "-"
    number = float(value)
    if not math.isfinite(number):
        return "-"
    return f"{number:.2f} hari"


def _fmt_ts_full(value: object) -> str:
    if value is None or pd.isna(value):
        return "-"
    return str(pd.Timestamp(value))


def _fmt_ts_short(value: object) -> str:
    if value is None or pd.isna(value):
        return "-"
    return pd.Timestamp(value).strftime("%Y-%m-%d %H:%M:%S")


def _print_wrapped(label: str, text: str) -> None:
    lines = textwrap.wrap(str(text), width=64) or [""]
    print(f"  {label:<12}: {lines[0]}")
    for line in lines[1:]:
        print(f"  {'':<12}  {line}")


def _activity_values(series: pd.Series) -> pd.Series:
    return (
        series.astype("string")
        .str.strip()
        .str.casefold()
        .fillna("")
    )


def _sorted_work(df: pd.DataFrame) -> pd.DataFrame:
    work = df.copy()
    if config.ORDER not in work.columns:
        work[config.ORDER] = range(len(work))
    return work.sort_values(
        [config.CASE_ID, config.TIMESTAMP, config.ORDER],
        kind="mergesort",
    ).reset_index(drop=True)


def _resolve_dataset(path: Path | None) -> Path:
    if path is not None:
        if not path.is_file():
            raise SystemExit(f"Dataset tidak ditemukan: {path}")
        return path

    for candidate in DEFAULT_DATASETS:
        if candidate.is_file():
            return candidate

    raise SystemExit(
        "Dataset tidak ditemukan. Letakkan di salah satu path berikut:\n"
        + "\n".join(f"- {candidate}" for candidate in DEFAULT_DATASETS)
    )


def _load_with_pm4py(path: Path) -> pd.DataFrame:
    try:
        import pm4py
    except ImportError as exc:
        raise SystemExit(
            "PM4Py belum terpasang. Jalankan: pip install -r requirements.txt"
        ) from exc

    log = pm4py.read_xes(str(path))
    if isinstance(log, pd.DataFrame):
        return log.copy()
    return pm4py.convert_to_dataframe(log)


def _normalize_contract(df: pd.DataFrame) -> pd.DataFrame:
    """Terapkan kontrak DataFrame A1 pada hasil baca PM4Py."""
    missing = [
        column for column in config.REQUIRED_COLUMNS if column not in df.columns
    ]
    if missing:
        raise ValueError(
            "Kolom wajib tidak ditemukan: " + ", ".join(missing)
        )

    work = df.copy()
    if config.ORDER not in work.columns:
        work[config.ORDER] = range(len(work))

    work[config.TIMESTAMP] = pd.to_datetime(
        work[config.TIMESTAMP],
        utc=True,
        errors="coerce",
        format="mixed",
    )
    invalid_timestamps = int(work[config.TIMESTAMP].isna().sum())
    if invalid_timestamps:
        raise ValueError(
            f"Ada {invalid_timestamps:,} timestamp yang tidak dapat dibaca."
        )

    return work.sort_values(
        [config.CASE_ID, config.TIMESTAMP, config.ORDER],
        kind="mergesort",
    ).reset_index(drop=True)


def _load_dataset(path: Path) -> tuple[pd.DataFrame, str, LogInfo | None]:
    if path.suffix.lower() == ".xes":
        df, info = load_xes(str(path))
        return df, "load_xes A1", info

    raw = _load_with_pm4py(path)
    return (
        _normalize_contract(raw),
        "PM4Py + normalisasi kontrak A1",
        None,
    )


def _print_load(
    df: pd.DataFrame,
    dataset: Path | str | None,
    loader_label: str,
    info: LogInfo | None,
    load_seconds: float | None,
) -> None:
    _section("LOAD DATASET")
    print(f"Dataset      : {dataset if dataset is not None else '-'}")
    print(f"Loader       : {loader_label}")
    if load_seconds is not None:
        print(f"Waktu load   : {load_seconds:.2f} detik")
    print(f"Event        : {len(df):,}")
    print(f"Case         : {df[config.CASE_ID].nunique(dropna=True):,}")
    print(f"Aktivitas    : {df[config.ACTIVITY].nunique(dropna=True):,}")

    report = validate_log(df)
    print(f"Validasi     : {'valid' if report.is_valid else 'TIDAK VALID'}")
    for error in report.errors:
        print(f"  - {error}")
    for warning in report.warnings:
        print(f"  ! {warning}")

    print("Kolom wajib  : " + ", ".join(config.REQUIRED_COLUMNS))
    print("Kolom opsional: " + ", ".join(config.OPTIONAL_COLUMNS))
    if info is not None:
        print(f"File         : {info.file_name}")
        print(f"Status       : {info.status}")


def _print_overview(df: pd.DataFrame) -> None:
    _section("OVERVIEW")
    overview = build_overview(df)
    print(f"Case             : {overview.n_cases:,}")
    print(f"Event            : {overview.n_events:,}")
    print(f"Aktivitas        : {len(overview.activity_counts):,}")
    print(
        "Rentang waktu    : "
        f"{_fmt_ts_full(overview.start_time)} - "
        f"{_fmt_ts_full(overview.end_time)}"
    )
    print(f"Mean cycle time  : {_fmt_days(overview.mean_cycle_days)}")

    if not overview.activity_counts.empty:
        print("Aktivitas terbanyak:")
        for activity, count in overview.activity_counts.head(10).items():
            print(f"  {str(activity)[:40]:<40} {count:>10,}")


def _print_result(result: AnalysisResult) -> None:
    _subsection(f"{result.code} - {result.title}")
    _print_wrapped("Rule", result.rule)
    print(f"  {'Lolos':<12}: {result.n_cases:,}")
    print(f"  {'Denominator':<12}: {result.denominator:,}")
    print(f"  {'Persentase':<12}: {_fmt_pct(result.percentage)}")
    print(f"  {'Mean cycle':<12}: {_fmt_days(result.mean_cycle_days)}")
    print(f"  {'Case IDs':<12}: {len(result.case_ids):,}")
    evidence_count = None if result.evidence is None else len(result.evidence)
    print(f"  {'Evidence':<12}: {_fmt_int(evidence_count)}")

    if result.notes:
        print("  Notes:")
        for note in result.notes:
            lines = textwrap.wrap(note, width=70) or [""]
            print(f"    - {lines[0]}")
            for line in lines[1:]:
                print(f"      {line}")

    if result.code == "11.15":
        details = result.details
        print(
            f"  {'Complete':<12}: "
            f"{_fmt_int(details.get('n_complete_events'))} event"
        )
        print(
            f"  {'All status':<12}: "
            f"{_fmt_int(details.get('n_all_status_events'))} event / "
            f"{_fmt_int(details.get('all_status_n_cases'))} case"
        )

    if result.code == "11.22":
        pairs = result.details.get("pairs") or []
        if pairs:
            print(
                "  Contoh pasangan "
                "(case, posisi O_Cancelled, posisi O_Accepted):"
            )
            for case_id, trigger, match in pairs[:3]:
                print(f"    - {case_id}: {trigger} -> {match}")


def _print_summary_table(results: list[AnalysisResult]) -> None:
    _section("RINGKASAN HASIL")
    print(
        f"{'Kode':<10} {'Lolos':>10} {'Denominator':>12} "
        f"{'Persentase':>11} {'Mean':>12} {'Evidence':>9}"
    )
    print("-" * 72)
    for result in results:
        evidence_count = (
            None if result.evidence is None else len(result.evidence)
        )
        print(
            f"{result.code:<10} {result.n_cases:>10,} "
            f"{result.denominator:>12,} "
            f"{_fmt_pct(result.percentage):>11} "
            f"{_fmt_days(result.mean_cycle_days):>12} "
            f"{_fmt_int(evidence_count):>9}"
        )


def _find_c_d_case(results: list[AnalysisResult]) -> str | None:
    result_c = next(
        (result for result in results if result.code == "11.7-C"),
        None,
    )
    result_d = next(
        (result for result in results if result.code == "11.7-D"),
        None,
    )
    if result_c is None or result_d is None:
        return None

    d_ids = {str(case_id) for case_id in result_d.case_ids}
    e_ids = {
        str(case_id)
        for result in results
        if result.code == "11.7-E"
        for case_id in result.case_ids
    }

    fallback: str | None = None
    for case_id in result_c.case_ids:
        text_id = str(case_id)
        if text_id not in d_ids:
            continue
        if fallback is None:
            fallback = text_id
        # Utamakan case yang tidak berakhir O_Cancelled agar C/D dan E jelas.
        if text_id not in e_ids:
            return text_id
    return fallback


def _find_mid_cancel_case(
    df: pd.DataFrame,
    e_case_ids: Iterable[object],
) -> str | None:
    """Cari case yang memuat O_Cancelled tetapi tidak berakhir O_Cancelled."""
    if df.empty:
        return None

    work = _sorted_work(df)
    last = work.groupby(
        config.CASE_ID,
        sort=False,
        dropna=True,
    ).tail(1)
    last_activity = {
        str(case_id): str(activity).strip().casefold()
        for case_id, activity in zip(
            last[config.CASE_ID],
            last[config.ACTIVITY],
        )
    }

    cancelled_norm = config.ACT_O_CANCELLED.strip().casefold()
    cancelled = work.loc[
        _activity_values(work[config.ACTIVITY]).eq(cancelled_norm)
    ]
    e_ids = {str(case_id) for case_id in e_case_ids}

    for case_id in cancelled[config.CASE_ID].drop_duplicates():
        text_id = str(case_id)
        if text_id in e_ids:
            continue
        if last_activity.get(text_id) != cancelled_norm:
            return text_id
    return None


def _first_case(result: AnalysisResult | None) -> str | None:
    if result is None or not result.case_ids:
        return None
    return str(result.case_ids[0])


def _select_trace_indices(
    events: pd.DataFrame,
    focus_mask: pd.Series,
    max_events: int,
) -> list[int]:
    """Pilih event fokus dan konteksnya agar trace panjang tetap terbaca."""
    total = len(events)
    if max_events <= 0 or total <= max_events:
        return list(range(total))

    focus_indices = [
        index
        for index, flag in enumerate(focus_mask.tolist())
        if flag
    ]
    priority: list[int] = []

    def add(index: int) -> None:
        if 0 <= index < total and index not in priority:
            priority.append(index)

    # Event terakhir dan pertama penting untuk membuktikan aturan endpoint.
    add(total - 1)
    add(0)
    for index in focus_indices:
        add(index)
    for index in focus_indices:
        add(index - 1)
        add(index + 1)
    for index in (1, 2, total - 2, total - 3):
        add(index)

    if len(priority) < max_events:
        for index in range(total):
            add(index)
            if len(priority) >= max_events:
                break

    return sorted(priority[:max_events])


def _print_trace(
    events: pd.DataFrame,
    focus_activities: tuple[str, ...],
    max_events: int,
) -> None:
    if events.empty:
        print("  (tidak ada event)")
        return

    focus = {
        str(activity).strip().casefold()
        for activity in focus_activities
    }
    activities = _activity_values(events["activity"])
    focus_mask = activities.isin(focus).fillna(False).astype(bool)
    indices = _select_trace_indices(events, focus_mask, max_events)
    shown = events.iloc[indices]

    print(f"  Menampilkan {len(shown):,} dari {len(events):,} event.")
    print(
        f"  {'pos':>4}  {'timestamp':<19}  {'activity':<30}  "
        f"{'lifecycle':<10}  {'resource':<18}  tanda"
    )
    for index, row in shown.iterrows():
        marker = "FOKUS" if bool(focus_mask.loc[index]) else ""
        lifecycle = row.get("lifecycle")
        resource = row.get("resource")
        lifecycle_text = (
            ""
            if lifecycle is None or pd.isna(lifecycle)
            else str(lifecycle)
        )
        resource_text = (
            ""
            if resource is None or pd.isna(resource)
            else str(resource)
        )
        print(
            f"  {int(row['position']):>4}  "
            f"{_fmt_ts_short(row['timestamp']):<19}  "
            f"{str(row['activity'])[:30]:<30}  "
            f"{lifecycle_text:<10}  "
            f"{resource_text[:18]:<18}  {marker}"
        )


def _print_case(
    df: pd.DataFrame,
    case_id: str | None,
    results: list[AnalysisResult],
    title: str,
    focus_activities: tuple[str, ...],
    max_events: int,
    note: str,
) -> None:
    if not case_id:
        print(f"\n[{title}] Tidak ada case yang cocok pada log ini.")
        return

    events = get_case_events(df, case_id)
    memberships = case_memberships(df, case_id, results)
    # A dan B adalah total, bukan filter; sembunyikan agar bukti C/D/E jelas.
    filter_memberships = [
        code for code in memberships if code in FILTER_CODES
    ]
    last_activity = (
        str(events.iloc[-1]["activity"]) if not events.empty else "-"
    )

    print(f"\n[{title}] {case_id}")
    print(
        "  Membership    : "
        f"{', '.join(filter_memberships) if filter_memberships else '-'}"
    )
    print(f"  Jumlah event  : {len(events):,}")
    print(f"  Event terakhir: {last_activity}")
    print(f"  Catatan       : {note}")
    _print_trace(events, focus_activities, max_events)


def _print_cases(
    df: pd.DataFrame,
    results: list[AnalysisResult],
    max_events: int,
) -> None:
    _section("BUKTI CASE")
    print(
        "Catatan: 11.7-A dan 11.7-B adalah total; membership hanya "
        "menampilkan kode filter C/D/E/11.15/11.22."
    )
    by_code = {result.code: result for result in results}
    result_e = by_code.get("11.7-E")
    e_case_ids = result_e.case_ids if result_e is not None else []

    _print_case(
        df,
        _find_c_d_case(results),
        results,
        "C + D",
        (config.ACT_O_ACCEPTED, config.ACT_O_REFUSED),
        max_events,
        "Case memuat O_Accepted dan O_Refused; masuk C dan D, "
        "tetapi dihitung sekali per analisis.",
    )
    _print_case(
        df,
        _first_case(result_e),
        results,
        "11.7-E",
        (config.ACT_O_CANCELLED,),
        max_events,
        "Event terakhir adalah O_Cancelled; ini syarat endpoint E.",
    )
    _print_case(
        df,
        _find_mid_cancel_case(df, e_case_ids),
        results,
        "BUKAN 11.7-E",
        (config.ACT_O_CANCELLED,),
        max_events,
        "O_Cancelled ada di trace, tetapi bukan event terakhir; "
        "tidak lolos E.",
    )
    _print_case(
        df,
        _first_case(by_code.get("11.15")),
        results,
        "11.15",
        (config.ACT_W_FRAUD,),
        max_events,
        "Minimal dua complete occurrence W_Assess Potential Fraud.",
    )
    _print_case(
        df,
        _first_case(by_code.get("11.22")),
        results,
        "11.22",
        (config.ACT_O_CANCELLED, config.ACT_O_ACCEPTED),
        max_events,
        "O_Cancelled muncul sebelum O_Accepted; event di antaranya "
        "boleh ada.",
    )


def _result_prefix(result: AnalysisResult) -> str:
    return result.code.lower().replace(".", "_").replace("-", "_")


def _print_export(
    results: list[AnalysisResult],
    output_dir: Path | str,
) -> None:
    _section("EXPORT CSV")
    target = Path(output_dir)
    target.mkdir(parents=True, exist_ok=True)

    summary_path = target / "summary.csv"
    export_summary(results, str(summary_path))
    print(f"Summary  : {summary_path}")
    print("Encoding : utf-8-sig (aman dibuka di Excel)")

    for result in results:
        path = target / f"{_result_prefix(result)}_cases.csv"
        export_cases(result, str(path), include_evidence=True)
        print(
            f"{result.code:<10}: {path} "
            f"({len(result.case_ids):,} case)"
        )


def _print_versions() -> None:
    _section("VERSI ENVIRONMENT")
    print(f"Python   : {platform.python_version()}")
    print(f"Platform : {platform.platform()}")
    for name in ("pandas", "pm4py", "PySide6"):
        try:
            module = importlib.import_module(name)
            version = getattr(module, "__version__", "?")
            print(f"{name:<9}: {version}")
        except Exception as exc:  # pragma: no cover - depends on local install
            print(f"{name:<9}: tidak tersedia ({type(exc).__name__})")


def _parse_sections(value: str) -> set[str]:
    raw = value.strip().lower()
    if raw == "all":
        return set(ALL_SECTIONS)

    sections = {
        part.strip() for part in raw.split(",") if part.strip()
    }
    if not sections:
        raise SystemExit("--section tidak boleh kosong.")

    unknown = sections - set(ALL_SECTIONS)
    if unknown:
        raise SystemExit(
            "Section tidak dikenal: "
            + ", ".join(sorted(unknown))
            + ". Pilihan: all, "
            + ", ".join(ALL_SECTIONS)
        )
    return sections


def run_demo(
    df: pd.DataFrame,
    *,
    dataset: Path | str | None = None,
    loader_label: str = "DataFrame",
    info: LogInfo | None = None,
    load_seconds: float | None = None,
    sections: Iterable[str] | str = ALL_SECTIONS,
    output_dir: Path | str = DEFAULT_OUTPUT_DIR,
    max_events: int = 20,
) -> list[AnalysisResult]:
    """Jalankan demo pada DataFrame yang sudah memakai kontrak A1."""
    missing = [
        column for column in config.REQUIRED_COLUMNS if column not in df.columns
    ]
    if missing:
        raise KeyError(
            "Kolom wajib tidak ditemukan: " + ", ".join(missing)
        )

    if isinstance(sections, str):
        active = _parse_sections(sections)
    else:
        active = set(sections)
    unknown = active - set(ALL_SECTIONS)
    if unknown:
        raise ValueError(
            "Section tidak dikenal: " + ", ".join(sorted(unknown))
        )

    _print_header()

    if "load" in active:
        _print_load(df, dataset, loader_label, info, load_seconds)
    if "overview" in active:
        _print_overview(df)

    need_11_7 = bool(active & {"11.7", "cases", "export"})
    need_11_15 = bool(active & {"11.15", "cases", "export"})
    need_11_22 = bool(active & {"11.22", "cases", "export"})

    results_11_7 = (
        _run_timed("11.7 A-E", lambda: run_11_7(df))
        if need_11_7
        else []
    )
    result_11_15 = (
        _run_timed("11.15", lambda: run_11_15(df))
        if need_11_15
        else None
    )
    result_11_22 = (
        _run_timed("11.22", lambda: run_11_22(df))
        if need_11_22
        else None
    )

    all_results: list[AnalysisResult] = list(results_11_7)
    if result_11_15 is not None:
        all_results.append(result_11_15)
    if result_11_22 is not None:
        all_results.append(result_11_22)

    if "11.7" in active:
        _section("EXERCISE 11.7 A-E")
        for result in results_11_7:
            _print_result(result)
    if "11.15" in active and result_11_15 is not None:
        _section("EXERCISE 11.15")
        _print_result(result_11_15)
    if "11.22" in active and result_11_22 is not None:
        _section("EXERCISE 11.22")
        _print_result(result_11_22)

    if all_results:
        _print_summary_table(all_results)
    if "cases" in active:
        _print_cases(df, all_results, max_events)
    if "export" in active:
        _print_export(all_results, output_dir)
    if "versions" in active:
        _print_versions()

    return all_results


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Demo backend A1-A4 BPIC17 Analyzer (progress demo).",
    )
    parser.add_argument(
        "--dataset",
        type=Path,
        default=None,
        help="Path file XES/XES.gz BPIC17.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help="Folder CSV hasil demo.",
    )
    parser.add_argument(
        "--section",
        default="all",
        help=(
            "Section yang dijalankan, dipisah koma: "
            + ", ".join(ALL_SECTIONS)
            + ", all."
        ),
    )
    parser.add_argument(
        "--max-events",
        type=int,
        default=20,
        help="Maksimum event per trace; 0 berarti semua event.",
    )
    parser.add_argument(
        "--no-export",
        action="store_true",
        help="Lewati section export.",
    )
    args = parser.parse_args(argv)

    sections = _parse_sections(args.section)
    if args.no_export:
        sections.discard("export")
    if not sections:
        raise SystemExit("Tidak ada section yang dijalankan.")
    if sections == {"versions"}:
        _print_versions()
        return 0

    dataset = _resolve_dataset(args.dataset)
    started = time.perf_counter()
    try:
        df, loader_label, info = _load_dataset(dataset)
    except (ValueError, ImportError) as exc:
        raise SystemExit(f"Gagal memuat dataset: {exc}") from exc
    elapsed = time.perf_counter() - started

    run_demo(
        df,
        dataset=dataset,
        loader_label=loader_label,
        info=info,
        load_seconds=elapsed,
        sections=sections,
        output_dir=args.output_dir,
        max_events=args.max_events,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
