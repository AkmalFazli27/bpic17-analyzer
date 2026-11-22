from __future__ import annotations

import pandas as pd
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from bpic17 import config
from bpic17.explorer.case_detail import case_memberships
from bpic17.gui.state import AppState, DatasetStatus
from bpic17.gui.widgets.case_table import CaseTable
from bpic17.gui.widgets.timeline_view import TimelineView
from bpic17.gui.workers import WorkerRunner


class ExplorerPanel(QWidget):
    """Case Explorer panel integrating CaseTable, TimelineView, and membership checks."""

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
        self.state.results_changed.connect(self._on_results_changed)
        self._on_dataset_changed()

    @property
    def runner(self) -> WorkerRunner:
        return self._runner

    @property
    def selected_case_id(self) -> str | None:
        return self._selected_case_id

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)

        title = QLabel("Case Explorer", self)
        title_font = title.font()
        title_font.setPointSize(title_font.pointSize() + 3)
        title_font.setBold(True)
        title.setFont(title_font)
        layout.addWidget(title)

        description = QLabel(
            "Eksplorasi setiap case dalam log aktif, cari case ID, periksa trace event, "
            "dan lihat keanggotaan case pada hasil analisis latihan.",
            self,
        )
        description.setWordWrap(True)
        layout.addWidget(description)

        self.status_label = QLabel("Belum ada dataset yang dimuat.", self)
        self.status_label.setObjectName("explorerStatusLabel")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)

        # Splitter between case table and details
        self.splitter = QSplitter(Qt.Orientation.Horizontal, self)
        self.splitter.setObjectName("explorerSplitter")

        # Left: Case table
        left_container = QWidget(self.splitter)
        left_layout = QVBoxLayout(left_container)
        left_layout.setContentsMargins(0, 0, 0, 0)
        self.case_table = CaseTable(parent=left_container)
        self.case_table.setObjectName("explorerCaseTable")
        self.case_table.case_selected.connect(self._on_case_selected)
        left_layout.addWidget(self.case_table)
        self.splitter.addWidget(left_container)

        # Right: Membership status & Timeline
        right_container = QWidget(self.splitter)
        right_layout = QVBoxLayout(right_container)
        right_layout.setContentsMargins(0, 0, 0, 0)

        self.membership_group = QGroupBox("Status Keanggotaan Analisis", right_container)
        self.membership_group.setObjectName("membershipGroup")
        membership_form = QFormLayout(self.membership_group)

        self.membership_summary = QLabel("Pilih case untuk melihat keanggotaan.", self.membership_group)
        self.membership_summary.setObjectName("membershipSummary")
        self.membership_summary.setWordWrap(True)
        membership_form.addRow("Ringkasan:", self.membership_summary)

        self.member_11_7 = QLabel("-", self.membership_group)
        self.member_11_7.setObjectName("member117Label")
        self.member_11_15 = QLabel("-", self.membership_group)
        self.member_11_15.setObjectName("member1115Label")
        self.member_11_18 = QLabel("-", self.membership_group)
        self.member_11_18.setObjectName("member1118Label")
        self.member_11_22 = QLabel("-", self.membership_group)
        self.member_11_22.setObjectName("member1122Label")

        membership_form.addRow("Exercise 11.7:", self.member_11_7)
        membership_form.addRow("Exercise 11.15:", self.member_11_15)
        membership_form.addRow("Exercise 11.18:", self.member_11_18)
        membership_form.addRow("Exercise 11.22:", self.member_11_22)
        right_layout.addWidget(self.membership_group)

        self.timeline_view = TimelineView(parent=right_container)
        self.timeline_view.setObjectName("explorerTimeline")
        right_layout.addWidget(self.timeline_view, 1)

        self.splitter.addWidget(right_container)
        self.splitter.setStretchFactor(0, 1)
        self.splitter.setStretchFactor(1, 2)
        layout.addWidget(self.splitter, 1)

    def select_case(self, case_id: str) -> bool:
        """Select a case by ID programmatically."""
        return self.case_table.select_case_id(case_id)

    def _on_case_selected(self, case_id: str) -> None:
        self._selected_case_id = case_id
        if self.state.has_dataset and self.state.df is not None:
            self.timeline_view.load_case(self.state.df, case_id)
        else:
            self.timeline_view.clear()

        self._refresh_membership()

    def _refresh_membership(self) -> None:
        case_id = self._selected_case_id
        if not case_id or not self.state.has_dataset or self.state.df is None:
            self.membership_summary.setText("Pilih case untuk melihat keanggotaan.")
            self.member_11_7.setText("-")
            self.member_11_15.setText("-")
            self.member_11_18.setText("-")
            self.member_11_22.setText("-")
            return

        all_results = self.state.all_results()
        if not all_results:
            self.membership_summary.setText(
                "Belum ada analisis yang dijalankan. Jalankan latihan "
                "(11.7, 11.15, 11.18, 11.22) untuk melihat status keanggotaan."
            )
            self.member_11_7.setText("Belum dijalankan")
            self.member_11_15.setText("Belum dijalankan")
            self.member_11_18.setText("Belum dijalankan")
            self.member_11_22.setText("Belum dijalankan")
            return

        matching_codes = case_memberships(self.state.df, case_id, all_results)

        if matching_codes:
            self.membership_summary.setText("Lolos kriteria: " + ", ".join(matching_codes))
        else:
            self.membership_summary.setText("Tidak memenuhi kriteria dari analisis yang sudah dijalankan.")

        # Update per-exercise indicators
        # 11.7
        res_11_7 = self.state.results_for("11.7")
        if res_11_7:
            m_11_7 = [code for code in matching_codes if code.startswith("11.7")]
            if m_11_7:
                self.member_11_7.setText(f"Lolos ({', '.join(m_11_7)})")
            else:
                self.member_11_7.setText("Tidak lolos")
        else:
            self.member_11_7.setText("Belum dijalankan")

        # 11.15
        if "11.15" in self.state.results_by_code:
            self.member_11_15.setText("Lolos" if "11.15" in matching_codes else "Tidak lolos")
        else:
            self.member_11_15.setText("Belum dijalankan")

        # 11.18
        if "11.18" in self.state.results_by_code:
            self.member_11_18.setText("Lolos" if "11.18" in matching_codes else "Tidak lolos")
        else:
            self.member_11_18.setText("Belum dijalankan")

        # 11.22
        if "11.22" in self.state.results_by_code:
            self.member_11_22.setText("Lolos" if "11.22" in matching_codes else "Tidak lolos")
        else:
            self.member_11_22.setText("Belum dijalankan")

    def _on_results_changed(self, code: str) -> None:
        self._refresh_membership()

    def _on_dataset_changed(self) -> None:
        self._selected_case_id = None
        self.timeline_view.clear()

        df = self.state.df
        if self.state.has_dataset and df is not None:
            if config.CASE_ID in df.columns:
                unique_cases = df[config.CASE_ID].dropna().unique().astype(str).tolist()
            else:
                unique_cases = []

            self.case_table.set_cases(unique_cases)
            self.status_label.setText(f"Dataset aktif: {len(unique_cases):,} case tersedia.")
        else:
            self.case_table.clear()
            if self.state.dataset_status is DatasetStatus.LOADING:
                self.status_label.setText("Memuat dataset...")
            elif self.state.dataset_status is DatasetStatus.ERROR:
                self.status_label.setText("Dataset gagal dimuat.")
            else:
                self.status_label.setText("Belum ada dataset yang dimuat.")

        self._refresh_membership()
