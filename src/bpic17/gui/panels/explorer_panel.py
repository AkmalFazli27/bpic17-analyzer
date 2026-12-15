from __future__ import annotations

import pandas as pd
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from bpic17 import config
from bpic17.explorer.case_detail import get_case_events
from bpic17.gui.state import AppState, DatasetStatus
from bpic17.gui.widgets.case_table import CaseTable
from bpic17.gui.widgets.empty_state import EmptyState
from bpic17.gui.widgets.page_header import PageHeader
from bpic17.gui.widgets.scroll_page import use_scroll_page
from bpic17.gui.widgets.section_card import SectionCard
from bpic17.gui.widgets.timeline_view import TimelineView
from bpic17.gui.workers import WorkerRunner


class ExplorerPanel(QWidget):
    """Case Explorer panel integrating CaseTable, case summary, and TimelineView."""

    dataset_requested = Signal()

    def __init__(
        self,
        state: AppState | None = None,
        runner: WorkerRunner | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.state = state if state is not None else AppState(self)
        self._runner = runner if runner is not None else WorkerRunner(self)
        self._selected_case_id: str | None = None

        self._build_ui()

        self.state.dataset_changed.connect(self._on_dataset_changed)
        self._on_dataset_changed()

    @property
    def runner(self) -> WorkerRunner:
        return self._runner

    @property
    def selected_case_id(self) -> str | None:
        return self._selected_case_id

    def _build_ui(self) -> None:
        layout = use_scroll_page(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        self.header = PageHeader(
            "Case Explorer",
            "Cari ID case di tabel kiri, lalu klik salah satu case untuk melihat ringkasan atribut dan urutan trace event-nya.",
            self,
        )
        layout.addWidget(self.header)

        self.status_label = QLabel("Belum ada dataset yang dimuat.", self)
        self.status_label.setObjectName("mutedText")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)

        self.empty_state = EmptyState(
            icon="⌕",
            title="Belum ada case untuk dijelajahi",
            description=(
                "Impor dataset XES terlebih dahulu. Setelah itu kamu dapat "
                "mencari case dan memeriksa urutan event-nya di sini."
            ),
            action_text="Buka halaman Dataset",
            parent=self,
        )
        self.empty_state.action_clicked.connect(self.dataset_requested)
        layout.addWidget(self.empty_state)

        self.splitter = QSplitter(Qt.Orientation.Horizontal, self)
        self.splitter.setObjectName("explorerSplitter")
        self.splitter.setHandleWidth(2)
        self.splitter.setMinimumHeight(660)

        # Left: Case table
        left_card = SectionCard(
            "Daftar Case",
            "Klik satu case untuk melihat ringkasan dan trace event.",
            self.splitter,
        )
        self.case_table = CaseTable(parent=left_card)
        self.case_table.setObjectName("explorerCaseTable")
        self.case_table.case_selected.connect(self._on_case_selected)
        left_card.add_widget(self.case_table, 1)
        self.splitter.addWidget(left_card)

        # Right: Case summary & Timeline
        right_container = QWidget(self.splitter)
        right_layout = QVBoxLayout(right_container)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(12)

        self.summary_group = SectionCard(
            "Ringkasan Case",
            "Informasi jumlah event, durasi, titik awal/akhir, dan resource pada case terpilih.",
            right_container,
        )
        sum_layout = self.summary_group.body_layout

        self.case_summary_label = QLabel(
            "Pilih case untuk melihat ringkasan.", self.summary_group
        )
        self.case_summary_label.setObjectName("mutedText")
        self.case_summary_label.setWordWrap(True)
        sum_layout.addWidget(self.case_summary_label)

        metrics_row = QHBoxLayout()
        metrics_row.setSpacing(14)

        def _make_metric(label_text: str) -> QLabel:
            container = QWidget(self.summary_group)
            cl = QVBoxLayout(container)
            cl.setContentsMargins(0, 0, 0, 0)
            cl.setSpacing(2)
            lbl_title = QLabel(label_text, container)
            lbl_title.setObjectName("captionText")
            cl.addWidget(lbl_title)
            val = QLabel("-", container)
            val.setObjectName("valueText")
            val.setWordWrap(True)
            cl.addWidget(val)
            metrics_row.addWidget(container, 1)
            return val

        self.case_events_value = _make_metric("Jumlah Event")
        self.case_duration_value = _make_metric("Durasi Case")
        self.case_start_value = _make_metric("Aktivitas Awal")
        self.case_end_value = _make_metric("Aktivitas Akhir")
        self.case_resources_value = _make_metric("Resource Unik")
        sum_layout.addLayout(metrics_row)
        right_layout.addWidget(self.summary_group)

        timeline_card = SectionCard(
            "Trace Case",
            "Urutan event pada case yang dipilih.",
            right_container,
        )
        self.timeline_view = TimelineView(parent=timeline_card)
        self.timeline_view.setObjectName("explorerTimeline")
        self.timeline_view.setMinimumHeight(460)
        timeline_card.add_widget(self.timeline_view, 1)
        right_layout.addWidget(timeline_card, 1)

        self.splitter.addWidget(right_container)
        self.splitter.setStretchFactor(0, 1)
        self.splitter.setStretchFactor(1, 2)
        layout.addWidget(self.splitter, 1)

    def select_case(self, case_id: str) -> bool:
        return self.case_table.select_case_id(case_id)

    def _on_case_selected(self, case_id: str) -> None:
        self._selected_case_id = case_id
        if self.state.has_dataset and self.state.df is not None:
            self.timeline_view.load_case(self.state.df, case_id)
        else:
            self.timeline_view.clear()
        self._refresh_case_summary()

    def _refresh_case_summary(self) -> None:
        case_id = self._selected_case_id
        if not case_id or not self.state.has_dataset or self.state.df is None:
            self.case_summary_label.setText("Pilih case untuk melihat ringkasan.")
            for lbl in (
                self.case_events_value,
                self.case_duration_value,
                self.case_start_value,
                self.case_end_value,
                self.case_resources_value,
            ):
                lbl.setText("-")
            return

        events = get_case_events(self.state.df, case_id)
        if events.empty:
            self.case_summary_label.setText(f"Case {case_id} tidak memiliki event.")
            for lbl in (
                self.case_events_value,
                self.case_duration_value,
                self.case_start_value,
                self.case_end_value,
                self.case_resources_value,
            ):
                lbl.setText("-")
            return

        n_events = len(events)
        first_act = str(events["activity"].iloc[0])
        last_act = str(events["activity"].iloc[-1])

        ts = pd.to_datetime(events["timestamp"], errors="coerce", utc=True).dropna()
        if len(ts) >= 2:
            dur_seconds = max(0.0, float((ts.max() - ts.min()).total_seconds()))
            if dur_seconds >= 86400:
                dur_str = f"{dur_seconds / 86400:.2f} hari"
            elif dur_seconds >= 3600:
                dur_str = f"{dur_seconds / 3600:.2f} jam"
            elif dur_seconds >= 60:
                dur_str = f"{dur_seconds / 60:.1f} menit"
            else:
                dur_str = f"{dur_seconds:.0f} detik"
        else:
            dur_str = "0 detik"

        res_series = events["resource"].dropna().astype(str)
        res_series = res_series[res_series.str.strip() != ""]
        n_res = int(res_series.nunique())

        self.case_summary_label.setText(f"Case ID: {case_id}")
        self.case_events_value.setText(f"{n_events:,}")
        self.case_duration_value.setText(dur_str)
        self.case_start_value.setText(first_act)
        self.case_end_value.setText(last_act)
        self.case_resources_value.setText(f"{n_res:,}" if n_res else "-")

    def _on_dataset_changed(self) -> None:
        self._selected_case_id = None
        self.timeline_view.clear()

        df = self.state.df
        has_data = self.state.has_dataset and df is not None
        self.empty_state.setVisible(
            not has_data and self.state.dataset_status is not DatasetStatus.LOADING
        )
        self.splitter.setVisible(has_data)

        if has_data and df is not None:
            if config.CASE_ID in df.columns:
                unique_cases = (
                    df[config.CASE_ID].dropna().unique().astype(str).tolist()
                )
            else:
                unique_cases = []
            self.case_table.set_cases(unique_cases)
            self.status_label.setText(
                f"Dataset aktif: {len(unique_cases):,} case tersedia."
            )
        else:
            self.case_table.clear()
            if self.state.dataset_status is DatasetStatus.LOADING:
                self.status_label.setText("Memuat dataset...")
            elif self.state.dataset_status is DatasetStatus.ERROR:
                self.status_label.setText("Dataset gagal dimuat.")
            else:
                self.status_label.setText("Belum ada dataset yang dimuat.")

        self._refresh_case_summary()
