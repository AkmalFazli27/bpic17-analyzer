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
from bpic17.explorer.case_detail import case_memberships
from bpic17.gui.state import AppState, DatasetStatus
from bpic17.gui.widgets.case_table import CaseTable
from bpic17.gui.widgets.empty_state import EmptyState
from bpic17.gui.widgets.page_header import PageHeader
from bpic17.gui.widgets.section_card import SectionCard
from bpic17.gui.widgets.timeline_view import TimelineView
from bpic17.gui.workers import WorkerRunner


def _set_badge(badge: QLabel, text: str, state: str) -> None:
    badge.setText(text)
    badge.setProperty("state", state)
    style = badge.style()
    if style is not None:
        style.unpolish(badge)
        style.polish(badge)


class ExplorerPanel(QWidget):
    """Case Explorer panel integrating CaseTable, TimelineView, and membership checks."""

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
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(16)

        self.header = PageHeader(
            "Explorer",
            "Telusuri case, cari ID, periksa trace event, dan lihat keanggotaan hasil analisis.",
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

        # Left: Case table
        left_card = SectionCard(
            "Daftar Case",
            "Klik satu case untuk melihat trace dan status keanggotaan.",
            self.splitter,
        )
        self.case_table = CaseTable(parent=left_card)
        self.case_table.setObjectName("explorerCaseTable")
        self.case_table.case_selected.connect(self._on_case_selected)
        left_card.add_widget(self.case_table, 1)
        self.splitter.addWidget(left_card)

        # Right: Membership status & Timeline
        right_container = QWidget(self.splitter)
        right_layout = QVBoxLayout(right_container)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(12)

        self.membership_group = SectionCard(
            "Status Keanggotaan Analisis",
            "Case yang lolos kriteria latihan yang sudah dijalankan.",
            right_container,
        )
        mem_layout = self.membership_group.body_layout

        self.membership_summary = QLabel(
            "Pilih case untuk melihat keanggotaan.", self.membership_group
        )
        self.membership_summary.setObjectName("mutedText")
        self.membership_summary.setWordWrap(True)
        mem_layout.addWidget(self.membership_summary)

        badge_row = QHBoxLayout()
        badge_row.setSpacing(10)

        def _make_badge(label_text: str, obj_name: str) -> tuple[QWidget, QLabel]:
            container = QWidget(self.membership_group)
            cl = QVBoxLayout(container)
            cl.setContentsMargins(0, 0, 0, 0)
            cl.setSpacing(2)
            lbl_title = QLabel(label_text, container)
            lbl_title.setObjectName("captionText")
            cl.addWidget(lbl_title)
            badge = QLabel("-", container)
            badge.setObjectName("membershipBadge")
            badge.setProperty("state", "pending")
            badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
            cl.addWidget(badge)
            return container, badge

        _, self.member_11_7 = _make_badge("Exercise 11.7", "member117Label")
        _, self.member_11_15 = _make_badge("Exercise 11.15", "member1115Label")
        _, self.member_11_18 = _make_badge("Exercise 11.18", "member1118Label")
        _, self.member_11_22 = _make_badge("Exercise 11.22", "member1122Label")

        badge_row.addWidget(self.member_11_7.parentWidget())
        badge_row.addWidget(self.member_11_15.parentWidget())
        badge_row.addWidget(self.member_11_18.parentWidget())
        badge_row.addWidget(self.member_11_22.parentWidget())
        badge_row.addStretch(1)
        mem_layout.addLayout(badge_row)
        right_layout.addWidget(self.membership_group)

        timeline_card = SectionCard(
            "Trace Case",
            "Urutan event pada case yang dipilih.",
            right_container,
        )
        self.timeline_view = TimelineView(parent=timeline_card)
        self.timeline_view.setObjectName("explorerTimeline")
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
        self._refresh_membership()

    def _refresh_membership(self) -> None:
        case_id = self._selected_case_id
        if not case_id or not self.state.has_dataset or self.state.df is None:
            self.membership_summary.setText(
                "Pilih case untuk melihat keanggotaan."
            )
            for badge in (
                self.member_11_7,
                self.member_11_15,
                self.member_11_18,
                self.member_11_22,
            ):
                _set_badge(badge, "-", "pending")
            return

        all_results = self.state.all_results()
        if not all_results:
            self.membership_summary.setText(
                "Belum ada analisis yang dijalankan. Jalankan latihan "
                "(11.7, 11.15, 11.18, 11.22) untuk melihat status keanggotaan."
            )
            for badge in (
                self.member_11_7,
                self.member_11_15,
                self.member_11_18,
                self.member_11_22,
            ):
                _set_badge(badge, "Belum dijalankan", "pending")
            return

        matching_codes = case_memberships(self.state.df, case_id, all_results)

        if matching_codes:
            self.membership_summary.setText(
                "Lolos kriteria: " + ", ".join(matching_codes)
            )
        else:
            self.membership_summary.setText(
                "Tidak memenuhi kriteria dari analisis yang sudah dijalankan."
            )

        res_11_7 = self.state.results_for("11.7")
        if res_11_7:
            m_11_7 = [code for code in matching_codes if code.startswith("11.7")]
            if m_11_7:
                _set_badge(
                    self.member_11_7,
                    f"Lolos ({', '.join(m_11_7)})",
                    "pass",
                )
            else:
                _set_badge(self.member_11_7, "Tidak lolos", "fail")
        else:
            _set_badge(self.member_11_7, "Belum dijalankan", "pending")

        def _update(badge: QLabel, code: str) -> None:
            if code in self.state.results_by_code:
                if code in matching_codes:
                    _set_badge(badge, "Lolos", "pass")
                else:
                    _set_badge(badge, "Tidak lolos", "fail")
            else:
                _set_badge(badge, "Belum dijalankan", "pending")

        _update(self.member_11_15, "11.15")
        _update(self.member_11_18, "11.18")
        _update(self.member_11_22, "11.22")

    def _on_results_changed(self, code: str) -> None:
        self._refresh_membership()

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

        self._refresh_membership()
