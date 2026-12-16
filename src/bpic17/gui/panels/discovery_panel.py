"""Halaman Process Discovery (F09–F12) dan Catatan Eksekusi (Anggota 5).

Menyatukan preprocessing log sekali (`prepare_log`), discovery Petri net
(`run_alpha`, `run_inductive`), visualisasi interaktif (`PetriView`), serta
evaluasi soundness dan empat dimensi kualitas (`evaluate_quality`,
`QualityCard`) melalui worker thread tanpa membekukan UI.
"""

from __future__ import annotations

import csv
import json
import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd
import pm4py
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QTabWidget,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from bpic17 import config
from bpic17.gui.state import AppState, DatasetStatus
from bpic17.gui.widgets.dataframe_model import DataFrameTableModel
from bpic17.gui.widgets.empty_state import EmptyState
from bpic17.gui.widgets.info_banner import InfoBanner
from bpic17.gui.widgets.page_header import PageHeader
from bpic17.gui.widgets.petri_view import PetriView
from bpic17.gui.widgets.quality_card import QualityCard
from bpic17.gui.widgets.scroll_page import use_scroll_page
from bpic17.gui.widgets.section_card import SectionCard
from bpic17.gui.widgets.stat_card import StatCard
from bpic17.gui.widgets.table_utils import configure_table, fit_table_columns
from bpic17.gui.workers import AnalysisWorker, WorkerRunner
from bpic17.mining.discovery import run_alpha, run_heuristics, run_inductive
from bpic17.mining.preprocess import DEFAULT_MAPPING, normalize_mapping, prepare_log
from bpic17.mining.quality import evaluate_quality
from bpic17.mining.render import (
    check_graphviz,
    format_markings,
    summarize_petri_net,
)
from bpic17.models import MetricValue, ModelResult, PreparedLog, QualityReport

ALGORITHM_SPECS: tuple[tuple[str, str, str], ...] = (
    ("alpha", "Alpha", "Alpha Miner"),
    ("heuristics", "Heuristics", "Heuristics Miner"),
    ("inductive", "Inductive", "Inductive Miner"),
)


def _tab_index_for(algorithm: str) -> int:
    for idx, (key, _tab_title, _full_name) in enumerate(ALGORITHM_SPECS):
        if key == algorithm:
            return idx
    return 0

_EXCEPTION_LINE_RE = re.compile(
    r"^(?:[A-Za-z_][A-Za-z0-9_.]*(?:Error|Exception)):\s*(.*)$"
)


def _extract_friendly_error(tb_text: str, fallback: str) -> tuple[str, str]:
    """Pisahkan pesan ramah pengguna dari detail traceback teknis."""
    cleaned = (tb_text or "").strip()
    if not cleaned:
        return fallback, ""

    lines = cleaned.splitlines()
    exc_index: int | None = None
    for idx in range(len(lines) - 1, -1, -1):
        line = lines[idx]
        if line.startswith((" ", "\t", "File ", "Traceback ")):
            if exc_index is not None:
                break
            continue
        if _EXCEPTION_LINE_RE.match(line):
            exc_index = idx
            break

    if exc_index is not None:
        match = _EXCEPTION_LINE_RE.match(lines[exc_index])
        first = match.group(1).strip() if match is not None else ""
        tail = [first] if first else []
        tail.extend(lines[exc_index + 1 :])
        friendly = "\n".join(tail).strip()
        if friendly:
            return friendly, cleaned

    non_empty = [line.strip() for line in lines if line.strip()]
    return (non_empty[-1] if non_empty else fallback), cleaned


def _json_safe(value: Any) -> Any:
    """Konversi objek diagnostik PM4Py menjadi struktur aman untuk JSON."""
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, Mapping):
        return {
            str(getattr(k, "value", k)): _json_safe(v)
            for k, v in value.items()
        }
    if isinstance(value, (list, tuple, set, frozenset)):
        items = [_json_safe(item) for item in value]
        if isinstance(value, (set, frozenset)):
            return sorted(items, key=str)
        return items
    return str(value)


def format_soundness_label(metric: MetricValue | None) -> str:
    """Ubah `MetricValue` soundness menjadi `'Sound'`, `'Not Sound'`, atau `'N/A'`."""
    if metric is None or metric.status != "ok" or metric.value is None:
        return "N/A"
    if metric.value is True:
        return "Sound"
    if metric.value is False:
        return "Not Sound"
    return "N/A"


def format_numeric_metric(metric: MetricValue | None, precision: int = 6) -> str:
    """Format nilai metrik numerik; kembalikan `'N/A'` bila gagal (bukan 0)."""
    if metric is None or metric.status != "ok" or metric.value is None:
        return "N/A"
    if isinstance(metric.value, bool):
        return "N/A"
    try:
        return f"{float(metric.value):.{precision}f}"
    except (TypeError, ValueError):
        return "N/A"


def format_params_text(algorithm: str, params: Mapping[str, Any] | None) -> str:
    """Format parameter model secara ringkas dan konsisten."""
    if not params:
        return "default"
    parts = [f"{key} = {value}" for key, value in sorted(params.items())]
    return ", ".join(parts)


def _metric_dict(
    metric: MetricValue | None,
    *,
    is_soundness: bool = False,
) -> dict[str, Any]:
    if metric is None:
        return {
            "status": "na",
            "value": None,
            "display": "N/A",
            "reason": "Metrik tidak tersedia.",
            "seconds": None,
        }
    if is_soundness:
        display = format_soundness_label(metric)
        raw_val: bool | float | None = (
            bool(metric.value)
            if metric.status == "ok" and isinstance(metric.value, bool)
            else None
        )
    else:
        display = format_numeric_metric(metric, precision=6)
        raw_val = (
            float(metric.value)
            if metric.status == "ok"
            and metric.value is not None
            and not isinstance(metric.value, bool)
            else None
        )
    return {
        "status": metric.status,
        "value": raw_val,
        "display": display,
        "reason": metric.reason if metric.status == "na" else None,
        "seconds": metric.seconds,
    }


@dataclass(frozen=True)
class ExecutionRecord:
    """Satu baris catatan eksekusi eksperimen dari `ModelResult` + `QualityReport`."""

    run_id: int
    timestamp_utc: str
    dataset: str
    column_mapping: dict[str, str]
    is_filtered: bool
    active_filters: list[str]
    data_signature: str
    n_cases: int
    n_events: int
    algorithm: str
    params: dict[str, Any]
    pm4py_version: str
    discovery_seconds: float
    n_places: int
    n_transitions: int
    n_arcs: int
    initial_marking: str
    final_marking: str
    soundness: MetricValue
    fitness: MetricValue
    precision: MetricValue
    generalization: MetricValue
    simplicity: MetricValue
    diagnostics: dict[str, Any] | None = None
    warnings: list[str] = field(default_factory=list)
    n_visible_transitions: int = 0
    n_silent_transitions: int = 0

    @classmethod
    def from_run(
        cls,
        *,
        run_id: int,
        dataset: str,
        column_mapping: Mapping[str, str],
        is_filtered: bool,
        active_filters: list[str],
        prepared: PreparedLog,
        model: ModelResult,
        report: QualityReport,
        timestamp_utc: str | None = None,
    ) -> ExecutionRecord:
        ts = timestamp_utc or datetime.now(timezone.utc).strftime(
            "%Y-%m-%dT%H:%M:%SZ"
        )
        counts = summarize_petri_net(model.net, model.im, model.fm)
        im_text, fm_text = format_markings(model.im, model.fm)
        safe_diag = (
            _json_safe(report.diagnostics)
            if report.diagnostics is not None
            else None
        )
        return cls(
            run_id=run_id,
            timestamp_utc=ts,
            dataset=dataset,
            column_mapping=dict(column_mapping),
            is_filtered=bool(is_filtered),
            active_filters=list(active_filters),
            data_signature=model.data_signature,
            n_cases=int(model.n_cases),
            n_events=int(model.n_events),
            algorithm=str(model.algorithm),
            params=dict(model.params or {}),
            pm4py_version=str(model.pm4py_version),
            discovery_seconds=float(model.discovery_seconds),
            n_places=int(counts["n_places"]),
            n_transitions=int(counts["n_transitions"]),
            n_arcs=int(counts["n_arcs"]),
            initial_marking=im_text,
            final_marking=fm_text,
            soundness=report.soundness,
            fitness=report.fitness,
            precision=report.precision,
            generalization=report.generalization,
            simplicity=report.simplicity,
            diagnostics=safe_diag if isinstance(safe_diag, dict) else None,
            warnings=list(prepared.warnings),
            n_visible_transitions=int(counts["n_visible_transitions"]),
            n_silent_transitions=int(counts["n_silent_transitions"]),
        )

    def na_reasons_summary(self) -> str:
        reasons: list[str] = []
        for label, metric in (
            ("soundness", self.soundness),
            ("fitness", self.fitness),
            ("precision", self.precision),
            ("generalization", self.generalization),
            ("simplicity", self.simplicity),
        ):
            if metric.status == "na" and metric.reason:
                reasons.append(f"{label}: {metric.reason}")
        return "; ".join(reasons)

    def to_dict(self) -> dict[str, Any]:
        return {
            "run_id": self.run_id,
            "timestamp_utc": self.timestamp_utc,
            "dataset": self.dataset,
            "column_mapping": dict(self.column_mapping),
            "is_filtered": self.is_filtered,
            "active_filters": list(self.active_filters),
            "data_signature": self.data_signature,
            "n_cases": self.n_cases,
            "n_events": self.n_events,
            "algorithm": self.algorithm,
            "params": dict(self.params),
            "params_display": format_params_text(self.algorithm, self.params),
            "pm4py_version": self.pm4py_version,
            "discovery_seconds": self.discovery_seconds,
            "structure": {
                "n_places": self.n_places,
                "n_transitions": self.n_transitions,
                "n_visible_transitions": self.n_visible_transitions,
                "n_silent_transitions": self.n_silent_transitions,
                "n_arcs": self.n_arcs,
                "initial_marking": self.initial_marking,
                "final_marking": self.final_marking,
            },
            "soundness": _metric_dict(self.soundness, is_soundness=True),
            "fitness": _metric_dict(self.fitness),
            "precision": _metric_dict(self.precision),
            "generalization": _metric_dict(self.generalization),
            "simplicity": _metric_dict(self.simplicity),
            "diagnostics": self.diagnostics,
            "warnings": list(self.warnings),
        }

    def to_csv_row(self) -> dict[str, Any]:
        mapping_str = (
            f"case_id={self.column_mapping.get('case_id', '')}; "
            f"activity={self.column_mapping.get('activity', '')}; "
            f"timestamp={self.column_mapping.get('timestamp', '')}"
        )
        filters_str = (
            " | ".join(self.active_filters)
            if self.active_filters
            else "Tanpa filter"
        )
        return {
            "run_id": self.run_id,
            "timestamp_utc": self.timestamp_utc,
            "dataset": self.dataset,
            "column_mapping": mapping_str,
            "is_filtered": self.is_filtered,
            "active_filters": filters_str,
            "data_signature": self.data_signature,
            "n_cases": self.n_cases,
            "n_events": self.n_events,
            "algorithm": self.algorithm,
            "params": format_params_text(self.algorithm, self.params),
            "pm4py_version": self.pm4py_version,
            "discovery_seconds": f"{self.discovery_seconds:.6f}",
            "n_places": self.n_places,
            "n_transitions": self.n_transitions,
            "n_visible_transitions": self.n_visible_transitions,
            "n_silent_transitions": self.n_silent_transitions,
            "n_arcs": self.n_arcs,
            "initial_marking": self.initial_marking,
            "final_marking": self.final_marking,
            "soundness": format_soundness_label(self.soundness),
            "soundness_status": self.soundness.status,
            "soundness_reason": self.soundness.reason or "",
            "fitness": format_numeric_metric(self.fitness, precision=6),
            "fitness_status": self.fitness.status,
            "fitness_reason": self.fitness.reason or "",
            "precision": format_numeric_metric(self.precision, precision=6),
            "precision_status": self.precision.status,
            "precision_reason": self.precision.reason or "",
            "generalization": format_numeric_metric(
                self.generalization, precision=6
            ),
            "generalization_status": self.generalization.status,
            "generalization_reason": self.generalization.reason or "",
            "simplicity": format_numeric_metric(self.simplicity, precision=6),
            "simplicity_status": self.simplicity.status,
            "simplicity_reason": self.simplicity.reason or "",
            "warnings": " | ".join(self.warnings),
        }


CSV_COLUMNS: tuple[str, ...] = (
    "run_id",
    "timestamp_utc",
    "dataset",
    "column_mapping",
    "is_filtered",
    "active_filters",
    "data_signature",
    "n_cases",
    "n_events",
    "algorithm",
    "params",
    "pm4py_version",
    "discovery_seconds",
    "n_places",
    "n_transitions",
    "n_visible_transitions",
    "n_silent_transitions",
    "n_arcs",
    "initial_marking",
    "final_marking",
    "soundness",
    "soundness_status",
    "soundness_reason",
    "fitness",
    "fitness_status",
    "fitness_reason",
    "precision",
    "precision_status",
    "precision_reason",
    "generalization",
    "generalization_status",
    "generalization_reason",
    "simplicity",
    "simplicity_status",
    "simplicity_reason",
    "warnings",
)


def export_execution_records_json(
    records: list[ExecutionRecord],
    path: str | Path,
) -> Path:
    """Simpan daftar `ExecutionRecord` ke berkas JSON UTF-8."""
    if not records:
        raise ValueError("Belum ada catatan eksekusi untuk diekspor.")
    target = Path(path)
    if target.suffix.lower() != ".json":
        target = target.with_suffix(".json")
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "exported_at_utc": datetime.now(timezone.utc).strftime(
            "%Y-%m-%dT%H:%M:%SZ"
        ),
        "record_count": len(records),
        "runs": [record.to_dict() for record in records],
    }
    target.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    return target


def export_execution_records_csv(
    records: list[ExecutionRecord],
    path: str | Path,
) -> Path:
    """Simpan daftar `ExecutionRecord` ke berkas CSV UTF-8 BOM."""
    if not records:
        raise ValueError("Belum ada catatan eksekusi untuk diekspor.")
    target = Path(path)
    if target.suffix.lower() != ".csv":
        target = target.with_suffix(".csv")
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(CSV_COLUMNS))
        writer.writeheader()
        for record in records:
            writer.writerow(record.to_csv_row())
    return target


class _AlgorithmTab(QWidget):
    """Satu tab hasil model (Alpha atau Inductive) dengan viewer dan metrik."""

    def __init__(
        self,
        algorithm_key: str,
        display_name: str,
        *,
        worker_runner: WorkerRunner,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.algorithm_key = algorithm_key
        self.display_name = display_name

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(12)

        self.error_banner = InfoBanner("danger", "", "", self)
        self.error_banner.setVisible(False)
        layout.addWidget(self.error_banner)

        self.summary_label = QLabel(
            f"Belum ada hasil {display_name} pada log aktif.",
            self,
        )
        self.summary_label.setObjectName("mutedText")
        self.summary_label.setWordWrap(True)
        layout.addWidget(self.summary_label)

        self.petri_view = PetriView(
            title=f"Visualisasi Petri Net — {display_name}",
            subtitle=(
                "Zoom dengan roda mouse, geser dengan drag, sesuaikan tampilan "
                "(Fit), dan ekspor ke SVG atau PNG."
            ),
            worker_runner=worker_runner,
            parent=self,
        )
        layout.addWidget(self.petri_view, 1)

        self.quality_card = QualityCard(parent=self)
        layout.addWidget(self.quality_card)

    def set_model_summary(self, model: ModelResult) -> None:
        params_text = format_params_text(model.algorithm, model.params)
        self.summary_label.setText(
            f"{self.display_name} · Parameter: {params_text} · "
            f"Case: {model.n_cases:,} · Event: {model.n_events:,} · "
            f"Waktu discovery: {model.discovery_seconds:.4f} s · "
            f"PM4Py {model.pm4py_version}"
        )

    def show_failure(self, message: str, details: str = "") -> None:
        self.petri_view.clear()
        self.quality_card.clear()
        self.summary_label.setText(
            f"Eksekusi {self.display_name} gagal. Hasil sebelumnya tidak ditampilkan."
        )
        self.error_banner.set_level("danger")
        self.error_banner.set_message(message, details)

    def clear(self) -> None:
        self.error_banner.clear()
        self.petri_view.clear()
        self.quality_card.clear()
        self.summary_label.setText(
            f"Belum ada hasil {self.display_name} pada log aktif."
        )


def _run_discovery_stage(
    *,
    df: pd.DataFrame,
    mapping: Any,
    existing_prepared: PreparedLog | None,
    algorithm: str,
    noise_threshold: float,
    prepare_log_fn: Callable[..., PreparedLog],
    run_alpha_fn: Callable[[PreparedLog], ModelResult],
    run_inductive_fn: Callable[..., ModelResult],
    dependency_threshold: float = 0.5,
    and_threshold: float = 0.65,
    loop_two_threshold: float = 0.5,
    run_heuristics_fn: Callable[..., ModelResult] = run_heuristics,
) -> tuple[PreparedLog, ModelResult, bool]:
    """Jalankan `prepare_log` (hanya bila belum ada) lalu discovery di worker."""
    created_prepared = existing_prepared is None
    prepared = (
        prepare_log_fn(df, mapping)
        if existing_prepared is None
        else existing_prepared
    )
    if algorithm == "alpha":
        model = run_alpha_fn(prepared)
    elif algorithm == "heuristics":
        model = run_heuristics_fn(
            prepared,
            dependency_threshold=dependency_threshold,
            and_threshold=and_threshold,
            loop_two_threshold=loop_two_threshold,
        )
    elif algorithm == "inductive":
        model = run_inductive_fn(prepared, noise_threshold=noise_threshold)
    else:
        raise ValueError(f"Algoritma discovery tidak dikenal: {algorithm!r}.")
    return prepared, model, created_prepared


def _fallback_na_report(reason: str) -> QualityReport:
    """Bangun `QualityReport` berisi N/A penuh bila evaluasi gagal di tingkat atas."""
    return QualityReport(
        soundness=MetricValue.na(reason),
        fitness=MetricValue.na(reason),
        precision=MetricValue.na(reason),
        generalization=MetricValue.na(reason),
        simplicity=MetricValue.na(reason),
        diagnostics=None,
    )


class DiscoveryPanel(QWidget):
    """Halaman Process Discovery untuk Alpha, Heuristics, dan Inductive Miner."""

    dataset_requested = Signal()
    filter_requested = Signal()

    def __init__(
        self,
        state: AppState | None = None,
        runner: WorkerRunner | None = None,
        parent: QWidget | None = None,
        *,
        prepare_log_fn: Callable[..., PreparedLog] | None = None,
        run_alpha_fn: Callable[[PreparedLog], ModelResult] | None = None,
        run_heuristics_fn: Callable[..., ModelResult] | None = None,
        run_inductive_fn: Callable[..., ModelResult] | None = None,
        evaluate_quality_fn: Callable[
            [PreparedLog, ModelResult], QualityReport
        ]
        | None = None,
        render_fn: Callable[[Any, Any, Any], bytes] | None = None,
        graphviz_checker: Callable[[], tuple[bool, str]] | None = None,
    ) -> None:
        super().__init__(parent)
        self.state = state if state is not None else AppState(self)
        self._runner = runner if runner is not None else WorkerRunner(self)

        self._prepare_log_fn = (
            prepare_log_fn if prepare_log_fn is not None else prepare_log
        )
        self._run_alpha_fn = (
            run_alpha_fn if run_alpha_fn is not None else run_alpha
        )
        self._run_heuristics_fn = (
            run_heuristics_fn
            if run_heuristics_fn is not None
            else run_heuristics
        )
        self._run_inductive_fn = (
            run_inductive_fn
            if run_inductive_fn is not None
            else run_inductive
        )
        self._evaluate_quality_fn = (
            evaluate_quality_fn
            if evaluate_quality_fn is not None
            else evaluate_quality
        )
        self._render_fn = render_fn
        self._graphviz_checker = (
            graphviz_checker
            if graphviz_checker is not None
            else check_graphviz
        )

        self._run_token: int = 0
        self._is_running: bool = False
        self._last_error: str = ""
        self._syncing_selection: bool = False

        self._models: dict[str, ModelResult] = {}
        self._reports: dict[str, QualityReport] = {}
        self._execution_records: list[ExecutionRecord] = []

        self._build_ui()

        self.state.dataset_changed.connect(self._on_context_changed)
        self.state.filters_changed.connect(self._on_context_changed)
        self.state.models_changed.connect(self._on_models_changed)
        self.state.prepared_changed.connect(self._on_prepared_changed)

        self.refresh_graphviz_status()
        self._on_context_changed()

    # ------------------------------------------------------------------
    # Public properties & inspection helpers
    # ------------------------------------------------------------------
    @property
    def runner(self) -> WorkerRunner:
        return self._runner

    @property
    def is_running(self) -> bool:
        return self._is_running

    @property
    def last_error(self) -> str:
        return self._last_error

    @property
    def execution_records(self) -> list[ExecutionRecord]:
        return list(self._execution_records)

    def model_for(self, algorithm: str) -> ModelResult | None:
        return self._models.get(algorithm)

    def report_for(self, algorithm: str) -> QualityReport | None:
        return self._reports.get(algorithm)

    def tab_for(self, algorithm: str) -> _AlgorithmTab:
        return self.algorithm_tabs[algorithm]

    def selected_algorithm(self) -> str:
        data = self.algorithm_combo.currentData()
        valid = {key for key, _title, _full in ALGORITHM_SPECS}
        return str(data) if data in valid else "alpha"

    def current_tab_algorithm(self) -> str:
        idx = self.model_tabs.currentIndex()
        if 0 <= idx < len(ALGORITHM_SPECS):
            return ALGORITHM_SPECS[idx][0]
        return "alpha"

    # ------------------------------------------------------------------
    # UI Construction
    # ------------------------------------------------------------------
    def _build_ui(self) -> None:
        layout = use_scroll_page(self, content_min_height=820)

        self.header = PageHeader(
            "Process Discovery",
            "Pilih algoritma (Alpha, Heuristics, atau Inductive Miner), atur opsi evaluasi, lalu klik Jalankan Discovery "
            "untuk membangun Petri net, menilai kualitas model, dan merekam Catatan Eksekusi.",
            self,
        )
        layout.addWidget(self.header)

        # Header metadata row: log name, case/event counts, active filter, PM4Py version, discovery time
        meta_grid = QGridLayout()
        meta_grid.setContentsMargins(0, 0, 0, 0)
        meta_grid.setHorizontalSpacing(10)
        meta_grid.setVerticalSpacing(10)

        self.log_card = StatCard(
            "Nama Log",
            "Belum ada dataset",
            icon="▤",
            compact=True,
            parent=self,
        )
        self.log_name_value = self.log_card.value_label
        self.log_name_value.setObjectName("discoveryLogValue")

        self.counts_card = StatCard(
            "Case & Event",
            "0 case · 0 event",
            icon="◫",
            compact=True,
            parent=self,
        )
        self.counts_value = self.counts_card.value_label
        self.counts_value.setObjectName("discoveryCountsValue")

        self.filter_card = StatCard(
            "Filter Aktif",
            "Tanpa filter",
            icon="⌗",
            compact=True,
            parent=self,
        )
        self.filter_value = self.filter_card.value_label
        self.filter_value.setObjectName("discoveryFilterValue")

        self.pm4py_card = StatCard(
            "Versi PM4Py",
            pm4py.__version__,
            icon="◇",
            compact=True,
            parent=self,
        )
        self.pm4py_value = self.pm4py_card.value_label
        self.pm4py_value.setObjectName("discoveryPm4pyValue")

        self.time_card = StatCard(
            "Waktu Discovery",
            "-",
            icon="◷",
            subtitle="Tanpa impor & render",
            compact=True,
            parent=self,
        )
        self.discovery_time_value = self.time_card.value_label
        self.discovery_time_value.setObjectName("discoveryTimeValue")

        meta_grid.addWidget(self.log_card, 0, 0)
        meta_grid.addWidget(self.counts_card, 0, 1)
        meta_grid.addWidget(self.filter_card, 0, 2)
        meta_grid.addWidget(self.pm4py_card, 0, 3)
        meta_grid.addWidget(self.time_card, 0, 4)
        for col in range(5):
            meta_grid.setColumnStretch(col, 1)

        self.meta_container = QWidget(self)
        self.meta_container.setLayout(meta_grid)
        layout.addWidget(self.meta_container)

        # Graphviz availability banner
        self.graphviz_banner = InfoBanner("warning", "", "", self)
        self.graphviz_banner.setObjectName("discoveryGraphvizBanner")
        self.graphviz_banner.setVisible(False)
        layout.addWidget(self.graphviz_banner)

        # Lifecycle / preprocessing warnings banner
        self.warning_banner = InfoBanner("warning", "", "", self)
        self.warning_banner.setObjectName("discoveryWarningBanner")
        self.warning_banner.setVisible(False)
        layout.addWidget(self.warning_banner)

        # Empty state when no dataset is loaded
        self.empty_state = EmptyState(
            icon="⬡",
            title="Belum ada dataset untuk Process Discovery",
            description=(
                "Impor event log XES melalui halaman Dataset terlebih dahulu, "
                "lalu jalankan Alpha Miner, Heuristics Miner, atau Inductive Miner di sini."
            ),
            action_text="Buka halaman Dataset",
            parent=self,
        )
        self.empty_state.action_clicked.connect(self.dataset_requested)
        layout.addWidget(self.empty_state)

        # Main workspace container (visible when dataset is ready)
        self.workspace = QWidget(self)
        workspace_layout = QVBoxLayout(self.workspace)
        workspace_layout.setContentsMargins(0, 0, 0, 0)
        workspace_layout.setSpacing(16)

        # Control card: choose algorithm + parameters + run
        self.controls_card = SectionCard(
            "Konfigurasi & Eksekusi Discovery",
            "Pilih satu algoritma pada satu waktu. Ketiga algoritma memakai "
            "PreparedLog dan urutan event yang identik.",
            self.workspace,
        )
        controls_row = QHBoxLayout()
        controls_row.setContentsMargins(0, 0, 0, 0)
        controls_row.setSpacing(12)

        algo_label = QLabel("Algoritma:", self.controls_card)
        algo_label.setObjectName("valueText")
        controls_row.addWidget(algo_label)

        self.algorithm_combo = QComboBox(self.controls_card)
        self.algorithm_combo.setObjectName("discoveryAlgorithmCombo")
        self.algorithm_combo.setToolTip(
            "Pilih algoritma Process Discovery yang akan dijalankan"
        )
        for key, _tab_title, full_name in ALGORITHM_SPECS:
            self.algorithm_combo.addItem(full_name, userData=key)
        self.algorithm_combo.currentIndexChanged.connect(
            self._on_algorithm_combo_changed
        )
        controls_row.addWidget(self.algorithm_combo)
        controls_row.addStretch(1)

        self.run_button = QPushButton("Jalankan Discovery", self.controls_card)
        self.run_button.setObjectName("discoveryRunButton")
        self.run_button.setProperty("variant", "primary")
        self.run_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.run_button.setToolTip(
            "Jalankan Process Discovery dan evaluasi kualitas untuk algoritma terpilih"
        )
        self.run_button.clicked.connect(self.run_selected_discovery)
        controls_row.addWidget(self.run_button)

        self.controls_card.add_layout(controls_row)

        params_row = QHBoxLayout()
        params_row.setContentsMargins(0, 0, 0, 0)
        params_row.setSpacing(10)

        self.param_label = QLabel("Parameter:", self.controls_card)
        self.param_label.setObjectName("valueText")
        params_row.addWidget(self.param_label)

        self.alpha_param_hint = QLabel(
            "default (tanpa parameter tambahan)",
            self.controls_card,
        )
        self.alpha_param_hint.setObjectName("mutedText")
        params_row.addWidget(self.alpha_param_hint)

        self.noise_label = QLabel("noise_threshold:", self.controls_card)
        self.noise_label.setObjectName("mutedText")
        params_row.addWidget(self.noise_label)

        self.noise_spin = QDoubleSpinBox(self.controls_card)
        self.noise_spin.setObjectName("discoveryNoiseSpin")
        self.noise_spin.setRange(0.0, 1.0)
        self.noise_spin.setDecimals(2)
        self.noise_spin.setSingleStep(0.05)
        self.noise_spin.setValue(0.0)
        self.noise_spin.setToolTip(
            "Ambang noise Inductive Miner (0.00 = baseline tanpa penyaringan noise)"
        )
        params_row.addWidget(self.noise_spin)

        self.dep_label = QLabel("dependency_threshold:", self.controls_card)
        self.dep_label.setObjectName("mutedText")
        params_row.addWidget(self.dep_label)

        self.dep_spin = QDoubleSpinBox(self.controls_card)
        self.dep_spin.setObjectName("discoveryDepSpin")
        self.dep_spin.setRange(0.0, 1.0)
        self.dep_spin.setDecimals(2)
        self.dep_spin.setSingleStep(0.05)
        self.dep_spin.setValue(0.50)
        self.dep_spin.setToolTip("Ambang dependency Heuristics Miner (default PM4Py = 0.50)")
        params_row.addWidget(self.dep_spin)

        self.and_label = QLabel("and_threshold:", self.controls_card)
        self.and_label.setObjectName("mutedText")
        params_row.addWidget(self.and_label)

        self.and_spin = QDoubleSpinBox(self.controls_card)
        self.and_spin.setObjectName("discoveryAndSpin")
        self.and_spin.setRange(0.0, 1.0)
        self.and_spin.setDecimals(2)
        self.and_spin.setSingleStep(0.05)
        self.and_spin.setValue(0.65)
        self.and_spin.setToolTip("Ambang AND-split/join Heuristics Miner (default PM4Py = 0.65)")
        params_row.addWidget(self.and_spin)

        self.loop_label = QLabel("loop_two_threshold:", self.controls_card)
        self.loop_label.setObjectName("mutedText")
        params_row.addWidget(self.loop_label)

        self.loop_spin = QDoubleSpinBox(self.controls_card)
        self.loop_spin.setObjectName("discoveryLoopSpin")
        self.loop_spin.setRange(0.0, 1.0)
        self.loop_spin.setDecimals(2)
        self.loop_spin.setSingleStep(0.05)
        self.loop_spin.setValue(0.50)
        self.loop_spin.setToolTip("Ambang length-2 loop Heuristics Miner (default PM4Py = 0.50)")
        params_row.addWidget(self.loop_spin)

        params_row.addStretch(1)
        self.controls_card.add_layout(params_row)

        options_row = QHBoxLayout()
        options_row.setContentsMargins(0, 0, 0, 0)
        options_row.setSpacing(16)

        self.soundness_checkbox = QCheckBox(
            "Hitung Soundness (batas 15 detik)",
            self.controls_card,
        )
        self.soundness_checkbox.setObjectName("discoverySoundnessCheckbox")
        self.soundness_checkbox.setChecked(True)
        self.soundness_checkbox.setToolTip(
            "Periksa soundness WF-net dengan WOFLAN (dibatasi maksimal 15 detik "
            "agar model kompleks tidak menggantung UI)."
        )
        options_row.addWidget(self.soundness_checkbox)

        self.precision_checkbox = QCheckBox(
            "Hitung Precision",
            self.controls_card,
        )
        self.precision_checkbox.setObjectName("discoveryPrecisionCheckbox")
        self.precision_checkbox.setChecked(True)
        self.precision_checkbox.setToolTip(
            "Matikan untuk evaluasi cepat (~1–2 detik) tanpa replay precision "
            "pada log yang sangat bervariasi."
        )
        options_row.addWidget(self.precision_checkbox)
        options_row.addStretch(1)

        self.controls_card.add_layout(options_row)

        self.progress_bar = QProgressBar(self.controls_card)
        self.progress_bar.setObjectName("discoveryProgressBar")
        self.progress_bar.setRange(0, 0)
        self.progress_bar.setFixedHeight(6)
        self.progress_bar.setVisible(False)
        self.controls_card.add_widget(self.progress_bar)

        self.status_banner = InfoBanner("info", "", "", self.controls_card)
        self.status_banner.setObjectName("discoveryStatusBanner")
        self.status_banner.setVisible(False)
        self.controls_card.add_widget(self.status_banner)

        workspace_layout.addWidget(self.controls_card)

        # Model tabs: Alpha & Inductive preserve their own results independently
        self.model_tabs = QTabWidget(self.workspace)
        self.model_tabs.setObjectName("discoveryModelTabs")
        self.algorithm_tabs: dict[str, _AlgorithmTab] = {}
        for key, tab_title, full_name in ALGORITHM_SPECS:
            tab = _AlgorithmTab(
                key,
                full_name,
                worker_runner=self._runner,
                parent=self.model_tabs,
            )
            self.model_tabs.addTab(tab, tab_title)
            self.algorithm_tabs[key] = tab
        self.model_tabs.currentChanged.connect(self._on_model_tab_changed)
        workspace_layout.addWidget(self.model_tabs, 1)

        self.comparison_card = SectionCard(
            "Tabel Perbandingan Kualitas Model",
            "Perbandingan soundness, empat metrik kualitas PM4Py, dan struktur Petri net "
            "(menampilkan status dan keterangan bila N/A).",
            self.workspace,
        )
        self.comparison_model = DataFrameTableModel(parent=self)
        self.comparison_table = QTableView(self.comparison_card)
        self.comparison_table.setObjectName("discoveryComparisonTable")
        self.comparison_table.setModel(self.comparison_model)
        configure_table(self.comparison_table, stretch=True, sortable=False)
        self.comparison_table.setMinimumHeight(270)
        self.comparison_card.add_widget(self.comparison_table)
        workspace_layout.addWidget(self.comparison_card)

        layout.addWidget(self.workspace, 1)

        # Execution log card (Catatan Eksekusi) — always available for review & export
        self.history_card = SectionCard(
            "Catatan Eksekusi",
            "Setiap eksekusi mencatat dataset, filter aktif, jumlah case & event, "
            "algoritma, parameter, versi PM4Py, waktu discovery, serta soundness "
            "dan empat metrik (termasuk alasan N/A).",
            self,
        )
        history_actions = QHBoxLayout()
        history_actions.setContentsMargins(0, 0, 0, 0)
        history_actions.setSpacing(8)

        self.history_count_label = QLabel(
            "Belum ada catatan eksekusi.",
            self.history_card,
        )
        self.history_count_label.setObjectName("mutedText")
        history_actions.addWidget(self.history_count_label, 1)

        self.export_json_button = QPushButton(
            "Ekspor JSON...",
            self.history_card,
        )
        self.export_json_button.setObjectName("exportExecutionJsonButton")
        self.export_json_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.export_json_button.setToolTip(
            "Simpan catatan eksekusi ke berkas JSON"
        )
        self.export_json_button.clicked.connect(lambda: self.export_json())
        history_actions.addWidget(self.export_json_button)

        self.export_csv_button = QPushButton(
            "Ekspor CSV...",
            self.history_card,
        )
        self.export_csv_button.setObjectName("exportExecutionCsvButton")
        self.export_csv_button.setProperty("variant", "primary")
        self.export_csv_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.export_csv_button.setToolTip(
            "Simpan catatan eksekusi ke berkas CSV"
        )
        self.export_csv_button.clicked.connect(lambda: self.export_csv())
        history_actions.addWidget(self.export_csv_button)

        self.detail_history_button = QPushButton(
            "Lihat Detail...",
            self.history_card,
        )
        self.detail_history_button.setObjectName("detailExecutionHistoryButton")
        self.detail_history_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.detail_history_button.setToolTip(
            "Buka pop-up rincian lengkap eksekusi terpilih"
        )
        self.detail_history_button.clicked.connect(
            self.show_selected_history_detail
        )
        history_actions.addWidget(self.detail_history_button)

        self.clear_history_button = QPushButton(
            "Bersihkan Catatan",
            self.history_card,
        )
        self.clear_history_button.setObjectName("clearExecutionHistoryButton")
        self.clear_history_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.clear_history_button.clicked.connect(self.clear_execution_records)
        history_actions.addWidget(self.clear_history_button)

        self.history_card.add_layout(history_actions)

        self.history_banner = InfoBanner("info", "", "", self.history_card)
        self.history_banner.setVisible(False)
        self.history_card.add_widget(self.history_banner)

        self.history_model = DataFrameTableModel(parent=self)
        self.history_table = QTableView(self.history_card)
        self.history_table.setObjectName("executionHistoryTable")
        self.history_table.setModel(self.history_model)
        configure_table(self.history_table, stretch=True, sortable=True)
        self.history_table.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        self.history_table.setMinimumHeight(210)
        self.history_table.setToolTip(
            "Klik dua kali baris atau klik 'Lihat Detail...' untuk melihat rincian lengkap"
        )
        self.history_table.doubleClicked.connect(
            lambda _idx: self.show_selected_history_detail()
        )
        self.history_card.add_widget(self.history_table)

        layout.addWidget(self.history_card)

        self._update_parameter_visibility()
        self._refresh_comparison_table()
        self._refresh_history_table()

    # ------------------------------------------------------------------
    # Graphviz & Context Synchronization
    # ------------------------------------------------------------------
    def refresh_graphviz_status(self) -> bool:
        """Periksa ketersediaan Graphviz `dot` dan tampilkan petunjuk bila belum ada."""
        available, message = self._graphviz_checker()
        if available:
            self.graphviz_banner.clear()
        else:
            lines = (message or "").strip().splitlines()
            headline = (
                lines[0]
                if lines
                else "Graphviz ('dot') belum terpasang; visualisasi Petri net tidak dapat dirender."
            )
            self.graphviz_banner.set_level("warning")
            self.graphviz_banner.set_message(
                f"{headline} Discovery dan evaluasi metrik tetap dapat dijalankan. "
                "Klik Detail untuk petunjuk instalasi Graphviz.",
                details=message,
            )
        return available

    def _active_mapping_dict(self) -> dict[str, str]:
        if self.state.column_mapping is not None:
            try:
                return normalize_mapping(self.state.column_mapping)
            except Exception:
                pass
        for candidate_df in (self.state.df, self.state.raw_df):
            if candidate_df is not None and "column_mapping" in candidate_df.attrs:
                try:
                    return normalize_mapping(
                        candidate_df.attrs["column_mapping"]
                    )
                except Exception:
                    pass
        return dict(DEFAULT_MAPPING)

    def _active_filter_descriptions(self) -> list[str]:
        return [f.describe() for f in self.state.filter_engine.filters]

    @staticmethod
    def _count_df(df: pd.DataFrame | None) -> tuple[int, int]:
        if df is None or df.empty:
            return 0, 0
        events = len(df)
        cases = (
            int(df[config.CASE_ID].dropna().nunique())
            if config.CASE_ID in df.columns
            else 0
        )
        return cases, events

    def _refresh_header(self) -> None:
        info = self.state.log_info
        mapping = self._active_mapping_dict()
        mapping_text = (
            f"{mapping['case_id']} · {mapping['activity']} · "
            f"{mapping['timestamp']}"
        )

        if info is not None:
            self.log_card.set_value(info.file_name)
            self.log_card.set_subtitle(f"Kolom: {mapping_text}")
            self.log_card.setToolTip(
                f"Dataset: {info.file_name}\nPemetaan kolom: {mapping_text}"
            )
        else:
            self.log_card.set_value("Belum ada dataset")
            self.log_card.set_subtitle("")
            self.log_card.setToolTip("Belum ada dataset yang dimuat")

        filters = self._active_filter_descriptions()
        if filters:
            joined = "; ".join(filters)
            short = joined if len(joined) <= 52 else f"{joined[:49]}..."
            self.filter_card.set_value(f"{len(filters)} filter aktif")
            self.filter_card.set_subtitle(short)
            self.filter_card.setToolTip("\n".join(filters))
        else:
            self.filter_card.set_value("Tanpa filter")
            self.filter_card.set_subtitle("Seluruh log aktif")
            self.filter_card.setToolTip("Tidak ada filter yang diterapkan")

        current_algo = self.current_tab_algorithm()
        active_model = self._models.get(current_algo)
        active_cases, active_events = self._count_df(self.state.df)
        orig_cases, orig_events = (
            (info.n_cases, info.n_events)
            if info is not None
            else self._count_df(self.state.raw_df)
        )

        if active_model is not None:
            self.counts_card.set_value(
                f"{active_model.n_cases:,} case · {active_model.n_events:,} event"
            )
            if self.state.is_filtered:
                self.counts_card.set_subtitle(
                    f"Dari {orig_cases:,} case · {orig_events:,} event"
                )
            else:
                self.counts_card.set_subtitle("Dievaluasi pada model")
            self.pm4py_card.set_value(active_model.pm4py_version)
            self.pm4py_card.set_subtitle(f"Tab {current_algo.capitalize()}")
            self.time_card.set_value(f"{active_model.discovery_seconds:.4f} s")
            self.time_card.set_subtitle(
                f"{current_algo.capitalize()} (tanpa impor & render)"
            )
        else:
            if info is not None:
                self.counts_card.set_value(
                    f"{active_cases:,} case · {active_events:,} event"
                )
                if self.state.is_filtered:
                    self.counts_card.set_subtitle(
                        f"Dari {orig_cases:,} case · {orig_events:,} event"
                    )
                else:
                    self.counts_card.set_subtitle("Log aktif siap dieksekusi")
            else:
                self.counts_card.set_value("0 case · 0 event")
                self.counts_card.set_subtitle("")
            self.pm4py_card.set_value(pm4py.__version__)
            self.pm4py_card.set_subtitle("Paket terpasang")
            self.time_card.set_value("-")
            self.time_card.set_subtitle("Tanpa impor & render")

    def _update_parameter_visibility(self) -> None:
        algo = self.selected_algorithm()
        is_alpha = algo == "alpha"
        is_inductive = algo == "inductive"
        is_heuristics = algo == "heuristics"

        self.alpha_param_hint.setVisible(is_alpha)
        self.noise_label.setVisible(is_inductive)
        self.noise_spin.setVisible(is_inductive)
        for widget in (
            self.dep_label,
            self.dep_spin,
            self.and_label,
            self.and_spin,
            self.loop_label,
            self.loop_spin,
        ):
            widget.setVisible(is_heuristics)

    def _on_algorithm_combo_changed(self, _index: int) -> None:
        self._update_parameter_visibility()
        if self._syncing_selection:
            return
        algo = self.selected_algorithm()
        target_index = _tab_index_for(algo)
        if self.model_tabs.currentIndex() != target_index:
            self._syncing_selection = True
            try:
                self.model_tabs.setCurrentIndex(target_index)
            finally:
                self._syncing_selection = False
        self._refresh_header()

    def _on_model_tab_changed(self, index: int) -> None:
        if self._syncing_selection:
            return
        if 0 <= index < len(ALGORITHM_SPECS):
            algo = ALGORITHM_SPECS[index][0]
            combo_index = self.algorithm_combo.findData(algo)
            if combo_index >= 0 and self.algorithm_combo.currentIndex() != combo_index:
                self._syncing_selection = True
                try:
                    self.algorithm_combo.setCurrentIndex(combo_index)
                    self._update_parameter_visibility()
                finally:
                    self._syncing_selection = False
        self._refresh_header()

    def _set_running_ui(self, running: bool) -> None:
        self._is_running = running
        has_data = (
            self.state.has_dataset
            and self.state.df is not None
            and self.state.dataset_status is DatasetStatus.READY
        )
        self.run_button.setEnabled((not running) and has_data)
        self.algorithm_combo.setEnabled(not running)
        self.noise_spin.setEnabled(not running)
        self.dep_spin.setEnabled(not running)
        self.and_spin.setEnabled(not running)
        self.loop_spin.setEnabled(not running)
        self.soundness_checkbox.setEnabled(not running)
        self.precision_checkbox.setEnabled(not running)
        self.progress_bar.setVisible(running)

    def _clear_all_tabs(self) -> None:
        self._models.clear()
        self._reports.clear()
        for tab in self.algorithm_tabs.values():
            tab.clear()
        self._refresh_comparison_table()

    def _sync_with_state_signature(self) -> bool:
        """Buang tampilan tab bila `prepared_log` / `model_results` di state tidak lagi cocok."""
        prepared = self.state.prepared_log
        state_models = self.state.model_results
        expected_sig = prepared.signature if prepared is not None else None

        invalidated = False
        if expected_sig is None or not state_models:
            if self._models or self._reports:
                invalidated = True
            for tab in self.algorithm_tabs.values():
                if tab.petri_view.invalidate_if_signature_changed(None):
                    invalidated = True
            if invalidated:
                self._clear_all_tabs()
            return invalidated

        for algo in list(self._models):
            model = self._models[algo]
            state_model = state_models.get(model.algorithm)
            if (
                model.data_signature != expected_sig
                or state_model is None
                or state_model.data_signature != expected_sig
            ):
                self._models.pop(algo, None)
                self._reports.pop(algo, None)
                self.algorithm_tabs[algo].clear()
                invalidated = True

        for tab in self.algorithm_tabs.values():
            if tab.petri_view.data_signature not in (None, expected_sig):
                tab.clear()
                invalidated = True

        if invalidated:
            self._refresh_comparison_table()
        return invalidated

    def _on_prepared_changed(self) -> None:
        prepared = self.state.prepared_log
        if prepared is not None and prepared.warnings:
            self.warning_banner.set_level("warning")
            self.warning_banner.set_message(" ".join(prepared.warnings))
        else:
            self.warning_banner.clear()
        self._sync_with_state_signature()
        self._refresh_header()

    def _on_models_changed(self, algorithm: str) -> None:
        if not algorithm or not self.state.model_results:
            had_displayed = bool(self._models or self._reports)
            self._run_token += 1
            self._set_running_ui(False)
            self._clear_all_tabs()
            self.warning_banner.clear()
            if had_displayed and self.state.has_dataset:
                self.status_banner.set_level("info")
                self.status_banner.set_message(
                    "Data, filter, atau pemetaan kolom berubah; hasil model "
                    "sebelumnya telah dibuang. Silakan jalankan discovery kembali."
                )
        else:
            self._sync_with_state_signature()
        self._refresh_header()

    def _on_context_changed(self) -> None:
        status = self.state.dataset_status
        has_data = self.state.has_dataset and self.state.df is not None

        # Any dataset/filter change while not matching current signature cancels active runs
        invalidated = self._sync_with_state_signature()
        if self._is_running and self.state.prepared_log is None:
            self._run_token += 1
            self._set_running_ui(False)
            invalidated = True

        if not has_data:
            self._run_token += 1
            self._clear_all_tabs()
            self.warning_banner.clear()
            self.empty_state.setVisible(status is not DatasetStatus.LOADING)
            self.workspace.setVisible(False)
            self._set_running_ui(False)
            if status is DatasetStatus.LOADING:
                self.status_banner.set_level("info")
                self.status_banner.set_message("Sedang memuat dataset...")
            elif status is DatasetStatus.ERROR:
                self.status_banner.set_level("danger")
                self.status_banner.set_message(
                    "Dataset gagal dimuat. Periksa halaman Dataset."
                )
            else:
                self.status_banner.clear()
            self._refresh_header()
            return

        self.empty_state.setVisible(False)
        self.workspace.setVisible(True)
        self._set_running_ui(self._is_running)

        if invalidated:
            self.status_banner.set_level("info")
            self.status_banner.set_message(
                "Data aktif atau filter diperbarui; hasil model lama telah "
                "dibuang agar tidak menampilkan hasil basi."
            )
        elif not self._models and not self._is_running and not self._last_error:
            self.status_banner.set_level("info")
            self.status_banner.set_message(
                "Pilih algoritma (Alpha, Heuristics, atau Inductive Miner), lalu klik "
                "'Jalankan Discovery'."
            )

        self._refresh_header()

    # ------------------------------------------------------------------
    # Discovery + Quality Execution Flow
    # ------------------------------------------------------------------
    def run_discovery(
        self,
        algorithm: str,
        *,
        noise_threshold: float | None = None,
        dependency_threshold: float | None = None,
        and_threshold: float | None = None,
        loop_two_threshold: float | None = None,
    ) -> None:
        """Jalankan satu algoritma (`'alpha'`, `'heuristics'`, atau `'inductive'`) secara asinkron."""
        valid = {key for key, _title, _full in ALGORITHM_SPECS}
        if algorithm not in valid:
            raise ValueError(
                f"Algoritma harus salah satu dari {sorted(valid)}, bukan {algorithm!r}."
            )
        combo_idx = self.algorithm_combo.findData(algorithm)
        if combo_idx >= 0:
            self.algorithm_combo.setCurrentIndex(combo_idx)
        if algorithm == "inductive" and noise_threshold is not None:
            self.noise_spin.setValue(float(noise_threshold))
        if algorithm == "heuristics":
            if dependency_threshold is not None:
                self.dep_spin.setValue(float(dependency_threshold))
            if and_threshold is not None:
                self.and_spin.setValue(float(and_threshold))
            if loop_two_threshold is not None:
                self.loop_spin.setValue(float(loop_two_threshold))
        self.run_selected_discovery()

    def run_selected_discovery(self) -> None:
        """Jalankan discovery dan evaluasi kualitas untuk pilihan aktif di UI."""
        if self._is_running:
            return
        if not self.state.has_dataset or self.state.df is None:
            self.status_banner.set_level("warning")
            self.status_banner.set_message(
                "Belum ada dataset aktif. Impor berkas XES di halaman Dataset terlebih dahulu."
            )
            return

        self.refresh_graphviz_status()

        algo = self.selected_algorithm()
        threshold = float(self.noise_spin.value())
        dep_th = float(self.dep_spin.value())
        and_th = float(self.and_spin.value())
        loop_th = float(self.loop_spin.value())
        self.model_tabs.setCurrentIndex(_tab_index_for(algo))

        # Clear previous result on THIS tab immediately so stale results never remain on error
        self._models.pop(algo, None)
        self._reports.pop(algo, None)
        target_tab = self.algorithm_tabs[algo]
        target_tab.clear()
        self._refresh_comparison_table()
        self._last_error = ""

        generation = self.state.data_generation
        df = self.state.df
        mapping = self.state.column_mapping
        existing_prepared = self.state.prepared_log

        self._run_token += 1
        token = self._run_token
        self._set_running_ui(True)
        self._refresh_header()

        if algo == "alpha":
            algo_title = "Alpha Miner (default)"
        elif algo == "heuristics":
            algo_title = (
                f"Heuristics Miner (dependency={dep_th:.2f}, "
                f"and={and_th:.2f}, loop_two={loop_th:.2f})"
            )
        else:
            algo_title = f"Inductive Miner (noise_threshold = {threshold:.2f})"
        self.status_banner.set_level("info")
        self.status_banner.set_message(
            f"Menjalankan {algo_title} di latar belakang..."
        )

        worker = AnalysisWorker(
            _run_discovery_stage,
            df=df,
            mapping=mapping,
            existing_prepared=existing_prepared,
            algorithm=algo,
            noise_threshold=threshold,
            prepare_log_fn=self._prepare_log_fn,
            run_alpha_fn=self._run_alpha_fn,
            run_inductive_fn=self._run_inductive_fn,
            dependency_threshold=dep_th,
            and_threshold=and_th,
            loop_two_threshold=loop_th,
            run_heuristics_fn=self._run_heuristics_fn,
        )
        self._runner.start(
            worker,
            on_finished=lambda res, t=token, g=generation, a=algo: (
                self._on_discovery_finished(t, g, a, res)
            ),
            on_error=lambda tb, t=token, g=generation, a=algo: (
                self._on_discovery_error(t, g, a, tb)
            ),
        )

    def _abort_if_stale(self, token: int, generation: int) -> bool:
        if token != self._run_token:
            return True
        if generation != self.state.data_generation:
            self._set_running_ui(False)
            self._clear_all_tabs()
            self.status_banner.set_level("info")
            self.status_banner.set_message(
                "Data, filter, atau pemetaan kolom berubah saat proses berjalan; "
                "hasil eksekusi lama diabaikan."
            )
            self._refresh_header()
            return True
        return False

    def _on_discovery_finished(
        self,
        token: int,
        generation: int,
        algo: str,
        payload: object,
    ) -> None:
        if self._abort_if_stale(token, generation):
            return

        if not isinstance(payload, tuple) or len(payload) != 3:
            self._on_discovery_error(
                token,
                generation,
                algo,
                "RuntimeError: Keluaran worker discovery tidak sesuai kontrak.",
            )
            return

        prepared, model, created_prepared = payload
        if not isinstance(prepared, PreparedLog) or not isinstance(
            model, ModelResult
        ):
            self._on_discovery_error(
                token,
                generation,
                algo,
                "RuntimeError: Objek PreparedLog atau ModelResult tidak valid.",
            )
            return

        if created_prepared:
            if not self.state.set_prepared_log(prepared, generation=generation):
                self._abort_if_stale(token, -1)
                return

        active_prepared = self.state.prepared_log
        if (
            active_prepared is None
            or model.data_signature != active_prepared.signature
        ):
            self._set_running_ui(False)
            self._clear_all_tabs()
            self.status_banner.set_level("info")
            self.status_banner.set_message(
                "Signature data berubah sebelum model disimpan; hasil lama diabaikan."
            )
            self._refresh_header()
            return

        if not self.state.set_model_result(model, generation=generation):
            self._abort_if_stale(token, -1)
            return

        self._models[algo] = model
        if active_prepared.warnings:
            self.warning_banner.set_level("warning")
            self.warning_banner.set_message(" ".join(active_prepared.warnings))
        else:
            self.warning_banner.clear()

        tab = self.algorithm_tabs[algo]
        tab.error_banner.clear()
        tab.set_model_summary(model)
        tab.petri_view.set_model(model, render_fn=self._render_fn)
        tab.quality_card.set_busy(True)
        self._refresh_comparison_table()
        self._refresh_header()

        self.status_banner.set_level("info")
        self.status_banner.set_message(
            f"Discovery {tab.display_name} selesai dalam "
            f"{model.discovery_seconds:.4f} detik. Menghitung soundness dan "
            "empat metrik kualitas..."
        )

        include_soundness = self.soundness_checkbox.isChecked()
        include_precision = self.precision_checkbox.isChecked()

        def _eval_quality(prep: PreparedLog, mod: ModelResult) -> QualityReport:
            if self._evaluate_quality_fn is evaluate_quality:
                return evaluate_quality(
                    prep,
                    mod,
                    include_soundness=include_soundness,
                    include_precision=include_precision,
                    soundness_timeout=15.0,
                )
            return self._evaluate_quality_fn(prep, mod)

        quality_worker = AnalysisWorker(
            _eval_quality,
            active_prepared,
            model,
        )
        self._runner.start(
            quality_worker,
            on_finished=lambda rep, t=token, g=generation, a=algo, p=active_prepared, m=model: (
                self._on_quality_finished(t, g, a, p, m, rep)
            ),
            on_error=lambda tb, t=token, g=generation, a=algo, p=active_prepared, m=model: (
                self._on_quality_error(t, g, a, p, m, tb)
            ),
        )

    def _on_discovery_error(
        self,
        token: int,
        generation: int,
        algo: str,
        tb_text: str,
    ) -> None:
        if self._abort_if_stale(token, generation):
            return

        self._set_running_ui(False)
        self._models.pop(algo, None)
        self._reports.pop(algo, None)

        friendly, details = _extract_friendly_error(
            tb_text,
            "Process discovery gagal dijalankan.",
        )
        self._last_error = tb_text or friendly

        tab = self.algorithm_tabs[algo]
        tab.show_failure(friendly, details)

        self.status_banner.set_level("danger")
        self.status_banner.set_message(
            f"Gagal menjalankan {tab.display_name}: {friendly}",
            details=details,
        )
        self._refresh_comparison_table()
        self._refresh_header()

    def _on_quality_finished(
        self,
        token: int,
        generation: int,
        algo: str,
        prepared: PreparedLog,
        model: ModelResult,
        result: object,
    ) -> None:
        if self._abort_if_stale(token, generation):
            return
        if (
            self.state.prepared_log is None
            or self.state.prepared_log.signature != model.data_signature
        ):
            self._set_running_ui(False)
            self._clear_all_tabs()
            self._refresh_header()
            return

        if not isinstance(result, QualityReport):
            self._on_quality_error(
                token,
                generation,
                algo,
                prepared,
                model,
                "RuntimeError: Evaluasi kualitas tidak mengembalikan QualityReport.",
            )
            return

        self._finalize_quality(algo, prepared, model, result)

    def _on_quality_error(
        self,
        token: int,
        generation: int,
        algo: str,
        prepared: PreparedLog,
        model: ModelResult,
        tb_text: str,
    ) -> None:
        if self._abort_if_stale(token, generation):
            return
        if (
            self.state.prepared_log is None
            or self.state.prepared_log.signature != model.data_signature
        ):
            self._set_running_ui(False)
            self._clear_all_tabs()
            self._refresh_header()
            return

        friendly, details = _extract_friendly_error(
            tb_text,
            "Evaluasi kualitas gagal dijalankan.",
        )
        self._last_error = tb_text or friendly
        fallback_report = _fallback_na_report(friendly)
        self._finalize_quality(
            algo,
            prepared,
            model,
            fallback_report,
            top_level_error=(friendly, details),
        )

    def _finalize_quality(
        self,
        algo: str,
        prepared: PreparedLog,
        model: ModelResult,
        report: QualityReport,
        *,
        top_level_error: tuple[str, str] | None = None,
    ) -> None:
        self._set_running_ui(False)
        self._reports[algo] = report

        tab = self.algorithm_tabs[algo]
        tab.quality_card.set_report(report, model)

        dataset_name = (
            self.state.log_info.file_name
            if self.state.log_info is not None
            else "-"
        )
        record = ExecutionRecord.from_run(
            run_id=len(self._execution_records) + 1,
            dataset=dataset_name,
            column_mapping=self._active_mapping_dict(),
            is_filtered=self.state.is_filtered,
            active_filters=self._active_filter_descriptions(),
            prepared=prepared,
            model=model,
            report=report,
        )
        self._execution_records.append(record)
        self._refresh_comparison_table()
        self._refresh_history_table()
        self._refresh_header()

        if top_level_error is not None:
            friendly, details = top_level_error
            self.status_banner.set_level("warning")
            self.status_banner.set_message(
                f"{tab.display_name} selesai, namun evaluasi metrik mengalami "
                f"kendala dan ditandai N/A: {friendly}",
                details=details,
            )
            return

        na_summary = record.na_reasons_summary()
        if na_summary:
            self.status_banner.set_level("warning")
            self.status_banner.set_message(
                f"{tab.display_name} selesai ({model.discovery_seconds:.4f} s). "
                "Sebagian metrik berstatus N/A — lihat kartu Kualitas Model "
                "atau Catatan Eksekusi untuk alasannya."
            )
        else:
            self.status_banner.set_level("success")
            self.status_banner.set_message(
                f"{tab.display_name} dan evaluasi kualitas selesai "
                f"(discovery {model.discovery_seconds:.4f} s)."
            )

    # ------------------------------------------------------------------
    # Comparison Table & Execution Log Table / Export (JSON / CSV)
    # ------------------------------------------------------------------
    @staticmethod
    def _format_comparison_metric(
        metric: MetricValue | None, *, is_soundness: bool = False
    ) -> str:
        if metric is None:
            return "-"
        if metric.status == "na":
            return f"N/A ({metric.reason})" if metric.reason else "N/A"
        if is_soundness:
            return format_soundness_label(metric)
        return format_numeric_metric(metric, precision=4)

    def _refresh_comparison_table(self) -> None:
        columns = ["Parameter", "Alpha Miner", "Heuristics Miner", "Inductive Miner"]
        metric_rows = [
            ("Soundness", "soundness", True),
            ("Fitness", "fitness", False),
            ("Precision", "precision", False),
            ("Generalization", "generalization", False),
            ("Simplicity", "simplicity", False),
        ]
        struct_rows = [
            ("Place", "n_places"),
            ("Visible Transition", "n_visible_transitions"),
            ("Silent Transition", "n_silent_transitions"),
            ("Arc", "n_arcs"),
        ]

        algo_counts: dict[str, dict[str, int] | None] = {}
        for key, _tab_title, _full_name in ALGORITHM_SPECS:
            model = self._models.get(key)
            algo_counts[key] = (
                summarize_petri_net(model.net, model.im, model.fm)
                if model is not None
                else None
            )

        rows: list[dict[str, str]] = []
        for param_label, attr_name, is_soundness in metric_rows:
            row: dict[str, str] = {"Parameter": param_label}
            for key, _tab_title, full_name in ALGORITHM_SPECS:
                report = self._reports.get(key)
                if report is not None:
                    val = self._format_comparison_metric(
                        getattr(report, attr_name), is_soundness=is_soundness
                    )
                elif self._models.get(key) is not None:
                    val = "Menghitung..."
                else:
                    val = "-"
                row[full_name] = val
            rows.append(row)

        for param_label, count_key in struct_rows:
            row = {"Parameter": param_label}
            for key, _tab_title, full_name in ALGORITHM_SPECS:
                counts = algo_counts.get(key)
                row[full_name] = f"{counts[count_key]:,}" if counts is not None else "-"
            rows.append(row)

        self.comparison_model.set_dataframe(pd.DataFrame(rows, columns=columns))

    def _refresh_history_table(self) -> None:
        columns = [
            "No",
            "Algoritma",
            "Parameter",
            "Case",
            "Event",
            "Waktu (s)",
            "Soundness",
            "Fitness",
            "Precision",
            "Generalization",
            "Simplicity",
        ]
        if not self._execution_records:
            self.history_model.set_dataframe(pd.DataFrame(columns=columns))
            self.history_count_label.setText("Belum ada catatan eksekusi.")
            self.detail_history_button.setEnabled(False)
            self.export_json_button.setEnabled(False)
            self.export_csv_button.setEnabled(False)
            self.clear_history_button.setEnabled(False)
            return

        rows = []
        for rec in self._execution_records:
            rows.append(
                {
                    "No": rec.run_id,
                    "Algoritma": rec.algorithm,
                    "Parameter": format_params_text(rec.algorithm, rec.params),
                    "Case": rec.n_cases,
                    "Event": rec.n_events,
                    "Waktu (s)": f"{rec.discovery_seconds:.4f}",
                    "Soundness": format_soundness_label(rec.soundness),
                    "Fitness": format_numeric_metric(rec.fitness, precision=4),
                    "Precision": format_numeric_metric(
                        rec.precision, precision=4
                    ),
                    "Generalization": format_numeric_metric(
                        rec.generalization, precision=4
                    ),
                    "Simplicity": format_numeric_metric(
                        rec.simplicity, precision=4
                    ),
                }
            )
        self.history_model.set_dataframe(pd.DataFrame(rows, columns=columns))
        self.history_count_label.setText(
            f"{len(self._execution_records)} eksekusi tercatat (klik 2x baris atau 'Lihat Detail...' untuk rincian lengkap)."
        )
        self.history_table.selectRow(len(self._execution_records) - 1)
        self.detail_history_button.setEnabled(True)
        self.export_json_button.setEnabled(True)
        self.export_csv_button.setEnabled(True)
        self.clear_history_button.setEnabled(True)

    def show_selected_history_detail(self) -> None:
        if not self._execution_records:
            return
        selection = self.history_table.selectionModel().selectedRows()
        if selection:
            row = selection[0].row()
            run_id_val = self.history_model.data(self.history_model.index(row, 0))
            try:
                run_id = int(run_id_val)
            except (TypeError, ValueError):
                run_id = self._execution_records[-1].run_id
        else:
            run_id = self._execution_records[-1].run_id

        rec = next((r for r in self._execution_records if r.run_id == run_id), None)
        if rec is None:
            return

        filter_text = (
            "; ".join(rec.active_filters) if rec.active_filters else "Tanpa filter"
        )
        na_text = rec.na_reasons_summary() or "-"

        dlg = QDialog(self)
        dlg.setWindowTitle(f"Detail Eksekusi #{rec.run_id}")
        dlg.setMinimumWidth(520)

        vbox = QVBoxLayout(dlg)
        vbox.setContentsMargins(20, 18, 20, 18)
        vbox.setSpacing(12)

        form = QFormLayout()
        form.setSpacing(8)
        entries = [
            ("Eksekusi", f"#{rec.run_id}"),
            ("Waktu (UTC)", rec.timestamp_utc),
            ("Dataset", f"{rec.dataset} ({rec.n_cases:,} case, {rec.n_events:,} event)"),
            ("Filter Aktif", filter_text),
            ("Algoritma", f"{rec.algorithm} ({format_params_text(rec.algorithm, rec.params)})"),
            ("Versi PM4Py", rec.pm4py_version),
            ("Waktu Discovery", f"{rec.discovery_seconds:.4f} detik"),
            (
                "Struktur Petri Net",
                f"{rec.n_places:,} place · {rec.n_transitions:,} transisi "
                f"({rec.n_visible_transitions:,} visible, {rec.n_silent_transitions:,} silent) · "
                f"{rec.n_arcs:,} arc",
            ),
            ("Soundness", format_soundness_label(rec.soundness)),
            ("Fitness", format_numeric_metric(rec.fitness, precision=4)),
            ("Precision", format_numeric_metric(rec.precision, precision=4)),
            ("Generalization", format_numeric_metric(rec.generalization, precision=4)),
            ("Simplicity", format_numeric_metric(rec.simplicity, precision=4)),
            ("Alasan N/A", na_text),
        ]
        for key, val in entries:
            val_lbl = QLabel(str(val), dlg)
            val_lbl.setWordWrap(True)
            val_lbl.setTextInteractionFlags(
                Qt.TextInteractionFlag.TextSelectableByMouse
            )
            form.addRow(f"{key}:", val_lbl)
        vbox.addLayout(form)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close, dlg)
        buttons.button(QDialogButtonBox.StandardButton.Close).setText("Tutup")
        buttons.rejected.connect(dlg.reject)
        buttons.accepted.connect(dlg.accept)
        vbox.addWidget(buttons)
        dlg.exec()

    def clear_execution_records(self) -> None:
        self._execution_records.clear()
        self.history_banner.clear()
        self._refresh_history_table()

    def export_json(self, path: str | Path | None = None) -> Path | None:
        """Ekspor catatan eksekusi ke JSON (lewat dialog simpan bila `path=None`)."""
        if not self._execution_records:
            self.history_banner.set_level("warning")
            self.history_banner.set_message(
                "Belum ada catatan eksekusi yang siap diekspor ke JSON."
            )
            return None

        target = path
        if target is None:
            chosen, _ = QFileDialog.getSaveFileName(
                self,
                "Simpan Catatan Eksekusi (JSON)",
                "catatan_eksekusi_discovery.json",
                "JSON Files (*.json);;All Files (*)",
            )
            if not chosen:
                return None
            target = chosen

        try:
            saved = export_execution_records_json(
                self._execution_records, target
            )
        except Exception as exc:
            self.history_banner.set_level("danger")
            self.history_banner.set_message(
                f"Gagal mengekspor JSON: {exc}"
            )
            return None

        self.history_banner.set_level("success")
        self.history_banner.set_message(
            f"Catatan eksekusi JSON berhasil disimpan ke {saved}"
        )
        return saved

    def export_csv(self, path: str | Path | None = None) -> Path | None:
        """Ekspor catatan eksekusi ke CSV (lewat dialog simpan bila `path=None`)."""
        if not self._execution_records:
            self.history_banner.set_level("warning")
            self.history_banner.set_message(
                "Belum ada catatan eksekusi yang siap diekspor ke CSV."
            )
            return None

        target = path
        if target is None:
            chosen, _ = QFileDialog.getSaveFileName(
                self,
                "Simpan Catatan Eksekusi (CSV)",
                "catatan_eksekusi_discovery.csv",
                "CSV Files (*.csv);;All Files (*)",
            )
            if not chosen:
                return None
            target = chosen

        try:
            saved = export_execution_records_csv(
                self._execution_records, target
            )
        except Exception as exc:
            self.history_banner.set_level("danger")
            self.history_banner.set_message(
                f"Gagal mengekspor CSV: {exc}"
            )
            return None

        self.history_banner.set_level("success")
        self.history_banner.set_message(
            f"Catatan eksekusi CSV berhasil disimpan ke {saved}"
        )
        return saved


__all__ = [
    "ALGORITHM_SPECS",
    "CSV_COLUMNS",
    "DiscoveryPanel",
    "ExecutionRecord",
    "export_execution_records_csv",
    "export_execution_records_json",
    "format_numeric_metric",
    "format_params_text",
    "format_soundness_label",
]
