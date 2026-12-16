"""Variants panel displaying trace variant frequencies and activity sequences."""
from __future__ import annotations

import pandas as pd
from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPen
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSplitter,
    QTabWidget,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from bpic17.filters.variation_filter import VariantInfo, extract_variants
from bpic17.gui.state import AppState, DatasetStatus
from bpic17.gui.style import theme_tokens
from bpic17.gui.widgets.dataframe_model import DataFrameTableModel
from bpic17.gui.widgets.empty_state import EmptyState
from bpic17.gui.widgets.page_header import PageHeader
from bpic17.gui.widgets.scroll_page import use_scroll_page
from bpic17.gui.widgets.section_card import SectionCard
from bpic17.gui.widgets.stat_card import StatCard
from bpic17.gui.widgets.table_utils import configure_table, fit_table_columns
from bpic17.gui.workers import AnalysisWorker, WorkerRunner


class _VariantFlowWidget(QWidget):
    """Disco-style vertical flow diagram for a single variant's activity sequence."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._activities: tuple[str, ...] = ()
        self._node_h = 36
        self._gap_h = 20
        self._pill_h = 24
        self._pad = 12
        self.setMinimumHeight(120)

    def set_activities(self, activities: tuple[str, ...]) -> None:
        self._activities = tuple(activities)
        if not self._activities:
            self.setMinimumHeight(120)
        else:
            total_h = (
                self._pad * 2
                + self._pill_h * 2
                + self._gap_h * (len(self._activities) + 1)
                + self._node_h * len(self._activities)
            )
            self.setMinimumHeight(total_h)
        self.updateGeometry()
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802 (Qt naming)
        super().paintEvent(event)
        tokens = theme_tokens()
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        if not self._activities:
            painter.setPen(QColor(tokens["text_subtle"]))
            painter.drawText(
                self.rect(),
                int(Qt.AlignmentFlag.AlignCenter),
                "Pilih varian di sebelah kiri untuk melihat alur aktivitas.",
            )
            return

        w = max(220, self.width())
        cx = w / 2.0
        box_w = min(max(190.0, w - 32.0), 340.0)
        y = float(self._pad)

        badge_font = QFont(self.font())
        badge_font.setPointSizeF(8.5)
        badge_font.setBold(True)

        text_font = QFont(self.font())
        text_font.setPointSizeF(9.5)
        text_font.setWeight(QFont.Weight.DemiBold)
        text_metrics = QFontMetrics(text_font)

        def _draw_arrow(y1: float, y2: float) -> None:
            pen = QPen(QColor(tokens["border_strong"]), 1.8)
            painter.setPen(pen)
            painter.drawLine(int(cx), int(y1), int(cx), int(y2 - 4))
            painter.setBrush(QColor(tokens["border_strong"]))
            painter.setPen(Qt.PenStyle.NoPen)
            pts = [
                (cx - 4.5, y2 - 6.0),
                (cx + 4.5, y2 - 6.0),
                (cx, y2),
            ]
            from PySide6.QtCore import QPointF
            from PySide6.QtGui import QPolygonF

            painter.drawPolygon(QPolygonF([QPointF(px, py) for px, py in pts]))

        # Start pill
        start_rect = QRectF(cx - 44, y, 88, self._pill_h)
        painter.setPen(QPen(QColor(tokens["success"]), 1.2))
        painter.setBrush(QColor(tokens["success_bg"]))
        painter.drawRoundedRect(start_rect, 12, 12)
        painter.setFont(badge_font)
        painter.setPen(QColor(tokens["success"]))
        painter.drawText(start_rect, int(Qt.AlignmentFlag.AlignCenter), "Mulai")
        y += self._pill_h

        for idx, act in enumerate(self._activities, start=1):
            _draw_arrow(y, y + self._gap_h)
            y += self._gap_h

            node_rect = QRectF(cx - box_w / 2.0, y, box_w, self._node_h)
            painter.setPen(QPen(QColor(tokens["primary"]), 1.3))
            painter.setBrush(QColor(tokens["surface"]))
            painter.drawRoundedRect(node_rect, 8, 8)

            # Step number badge
            step_rect = QRectF(node_rect.left() + 8, y + 7, 24, 22)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(tokens["primary_soft"]))
            painter.drawRoundedRect(step_rect, 6, 6)
            painter.setFont(badge_font)
            painter.setPen(QColor(tokens["primary"]))
            painter.drawText(step_rect, int(Qt.AlignmentFlag.AlignCenter), str(idx))

            # Activity label
            painter.setFont(text_font)
            painter.setPen(QColor(tokens["text"]))
            label_rect = QRectF(
                step_rect.right() + 10,
                y,
                node_rect.width() - 48,
                self._node_h,
            )
            elided = text_metrics.elidedText(
                act, Qt.TextElideMode.ElideRight, int(label_rect.width())
            )
            painter.drawText(
                label_rect,
                int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter),
                elided,
            )
            y += self._node_h

        # End pill
        _draw_arrow(y, y + self._gap_h)
        y += self._gap_h
        end_rect = QRectF(cx - 44, y, 88, self._pill_h)
        painter.setPen(QPen(QColor(tokens["border_strong"]), 1.2))
        painter.setBrush(QColor(tokens["surface_alt"]))
        painter.drawRoundedRect(end_rect, 12, 12)
        painter.setFont(badge_font)
        painter.setPen(QColor(tokens["text_muted"]))
        painter.drawText(end_rect, int(Qt.AlignmentFlag.AlignCenter), "Selesai")


class VariantsPanel(QWidget):
    """Displays trace variants extracted via ``extract_variants``."""

    dataset_requested = Signal()
    case_requested = Signal(str)

    def __init__(
        self,
        state: AppState | None = None,
        runner: WorkerRunner | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.state = state if state is not None else AppState(self)
        self._runner = runner if runner is not None else WorkerRunner(self)
        self._computing_df: pd.DataFrame | None = None
        self._variants: list[VariantInfo] = []
        self._variant_cases: dict[int, list[str]] = {}
        self._full_frame = pd.DataFrame(
            columns=["Varian", "Jumlah Case", "Persentase (%)", "Panjang Trace", "Urutan Aktivitas"]
        )

        self._build_ui()
        self.state.dataset_changed.connect(self._on_dataset_changed)
        self._on_dataset_changed()

    @property
    def runner(self) -> WorkerRunner:
        return self._runner

    def _build_ui(self) -> None:
        layout = use_scroll_page(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        self.header = PageHeader(
            "Varian Trace",
            "Kelompokkan case berdasarkan pola urutan aktivitas. Klik satu baris varian untuk melihat urutan aktivitas dan daftar case-nya.",
            self,
        )
        layout.addWidget(self.header)

        self.status_label = QLabel("Belum ada dataset yang dimuat.", self)
        self.status_label.setObjectName("mutedText")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)

        self.progress_bar = QProgressBar(self)
        self.progress_bar.setRange(0, 0)
        self.progress_bar.setFixedHeight(6)
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)

        self.empty_state = EmptyState(
            icon="⋔",
            title="Belum ada varian untuk ditampilkan",
            description=(
                "Impor dataset XES terlebih dahulu. Halaman ini akan mengelompokkan "
                "case berdasarkan urutan aktivitasnya."
            ),
            action_text="Buka halaman Dataset",
            parent=self,
        )
        self.empty_state.action_clicked.connect(self.dataset_requested)
        layout.addWidget(self.empty_state)

        self.summary_group = QWidget(self)
        summary_layout = QHBoxLayout(self.summary_group)
        summary_layout.setContentsMargins(0, 0, 0, 0)
        summary_layout.setSpacing(10)

        total_card = StatCard(
            "Total Varian",
            "-",
            subtitle="Pola urutan unik",
            parent=self.summary_group,
        )
        self.total_variants_value = total_card.value_label

        top5_card = StatCard(
            "Cakupan Top 5",
            "-",
            subtitle="Persentase case pada 5 varian teratas",
            parent=self.summary_group,
        )
        self.top5_coverage_value = top5_card.value_label

        top1_card = StatCard(
            "Varian Terbanyak",
            "-",
            subtitle="Frekuensi varian #1",
            parent=self.summary_group,
        )
        self.top_variant_value = top1_card.value_label
        self._top1_card = top1_card

        summary_layout.addWidget(total_card, 1)
        summary_layout.addWidget(top5_card, 1)
        summary_layout.addWidget(top1_card, 1)
        layout.addWidget(self.summary_group)

        self.search_row = QWidget(self)
        sr_layout = QHBoxLayout(self.search_row)
        sr_layout.setContentsMargins(0, 0, 0, 0)
        sr_layout.setSpacing(8)
        self.search_input = QLineEdit(self.search_row)
        self.search_input.setPlaceholderText("Cari varian berdasarkan aktivitas atau nomor varian...")
        self.search_input.setClearButtonEnabled(True)
        self.search_input.textChanged.connect(self._apply_search)
        sr_layout.addWidget(self.search_input, 1)
        layout.addWidget(self.search_row)

        self.splitter = QSplitter(Qt.Orientation.Horizontal, self)
        self.splitter.setHandleWidth(6)
        self.splitter.setMinimumHeight(600)

        left_card = SectionCard(
            "Daftar Varian",
            "Klik satu varian untuk melihat urutan aktivitas dan contoh case.",
            self.splitter,
        )
        self.variant_model = DataFrameTableModel(parent=self)
        self.variant_table = QTableView(left_card)
        self.variant_table.setObjectName("variantsTable")
        self.variant_table.setModel(self.variant_model)
        configure_table(self.variant_table, stretch=False, sortable=False)
        self.variant_table.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded
        )
        self.variant_table.setMinimumHeight(460)
        self.variant_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.variant_table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.variant_table.selectionModel().selectionChanged.connect(self._on_variant_selected)
        left_card.add_widget(self.variant_table, 1)

        right_card = SectionCard(
            "Detail Varian",
            "Urutan aktivitas lengkap dan contoh Case ID.",
            self.splitter,
        )
        self.detail_title = QLabel("Pilih varian di sebelah kiri.", right_card)
        self.detail_title.setObjectName("valueText")
        self.detail_title.setWordWrap(True)
        right_card.add_widget(self.detail_title)

        self.detail_tabs = QTabWidget(right_card)
        self.detail_tabs.setObjectName("variantDetailTabs")

        self.flow_scroll = QScrollArea(self.detail_tabs)
        self.flow_scroll.setWidgetResizable(True)
        self.flow_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.flow_scroll.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignHCenter)
        self.flow_widget = _VariantFlowWidget(self.flow_scroll)
        self.flow_scroll.setWidget(self.flow_widget)
        self.detail_tabs.addTab(self.flow_scroll, "Visual Flow")

        self.steps_list = QListWidget(self.detail_tabs)
        self.steps_list.setObjectName("variantStepsList")
        self.steps_list.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.detail_tabs.addTab(self.steps_list, "Daftar Langkah")

        self.detail_tabs.setMinimumHeight(320)
        right_card.add_widget(self.detail_tabs, 2)

        cases_hdr = QHBoxLayout()
        cases_hdr.setContentsMargins(0, 0, 0, 0)
        cases_hdr.setSpacing(8)
        cases_label = QLabel("Contoh Case ID (klik 2x untuk buka Trace Case)", right_card)
        cases_label.setObjectName("captionText")
        cases_hdr.addWidget(cases_label, 1)

        self.open_case_button = QPushButton("Lihat Trace Case", right_card)
        self.open_case_button.setObjectName("openVariantCaseButton")
        self.open_case_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.open_case_button.setEnabled(False)
        self.open_case_button.clicked.connect(self._open_selected_case)
        cases_hdr.addWidget(self.open_case_button)
        right_card.add_layout(cases_hdr)

        self.cases_list = QListWidget(right_card)
        self.cases_list.setObjectName("variantCasesList")
        self.cases_list.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.cases_list.setCursor(Qt.CursorShape.PointingHandCursor)
        self.cases_list.setMinimumHeight(140)
        self.cases_list.itemSelectionChanged.connect(self._on_case_item_selected)
        self.cases_list.itemDoubleClicked.connect(lambda _item: self._open_selected_case())
        right_card.add_widget(self.cases_list, 1)

        self.splitter.addWidget(left_card)
        self.splitter.addWidget(right_card)
        self.splitter.setSizes([640, 360])
        layout.addWidget(self.splitter, 1)

        self._set_content_visible(False)

    def _set_content_visible(self, visible: bool) -> None:
        self.summary_group.setVisible(visible)
        self.search_row.setVisible(visible)
        self.splitter.setVisible(visible)

    def _on_dataset_changed(self) -> None:
        status = self.state.dataset_status
        df = self.state.df

        if status is DatasetStatus.READY and df is not None and not df.empty:
            self._compute_variants(df)
            return

        self._computing_df = None
        self._clear_display()

        if status is DatasetStatus.LOADING:
            message = "Memuat dataset..."
        elif status is DatasetStatus.ERROR:
            message = "Dataset gagal dimuat. Periksa pesan error di halaman Dataset."
        else:
            message = "Dataset belum tersedia. Impor dataset melalui halaman Dataset."
        self.status_label.setText(message)
        self.status_label.setVisible(True)
        self.empty_state.setVisible(status is not DatasetStatus.LOADING)
        self.progress_bar.setVisible(status is DatasetStatus.LOADING)

    def _compute_variants(self, df: pd.DataFrame) -> None:
        self._computing_df = df
        self.progress_bar.setVisible(True)
        self.status_label.setText("Mengekstrak varian trace...")
        self.status_label.setVisible(True)
        self.empty_state.setVisible(False)
        self._set_content_visible(False)

        worker = AnalysisWorker(extract_variants, df)
        self._runner.start(
            worker,
            on_finished=lambda result, current=df: self._on_variants_ready(current, result),
            on_error=lambda message, current=df: self._on_variants_error(current, message),
        )

    def _on_variants_ready(self, df: pd.DataFrame, result: object) -> None:
        if self._computing_df is not df:
            return
        self._computing_df = None
        self.progress_bar.setVisible(False)

        if not isinstance(result, tuple) or len(result) != 2:
            self._on_variants_error(df, "Hasil ekstraksi varian tidak valid.")
            return

        case_to_variant, variants = result
        self._variants = list(variants)
        grouped: dict[int, list[str]] = {}
        for case_id, v_id in case_to_variant.items():
            bucket = grouped.setdefault(int(v_id), [])
            if len(bucket) < 50:
                bucket.append(str(case_id))
        self._variant_cases = grouped

        self._render_variants()

    def _on_variants_error(self, df: pd.DataFrame, message: str) -> None:
        if self._computing_df is not df:
            return
        self._computing_df = None
        self.progress_bar.setVisible(False)
        self._clear_display()
        self.status_label.setText(f"Gagal mengekstrak varian: {message}")
        self.status_label.setVisible(True)

    def _render_variants(self) -> None:
        total = len(self._variants)
        self.total_variants_value.setText(f"{total:,}")
        if total > 0:
            top5_pct = sum(v.case_pct for v in self._variants[:5])
            self.top5_coverage_value.setText(f"{top5_pct:.1f}%")
            top1 = self._variants[0]
            self.top_variant_value.setText(f"{top1.case_count:,}")
            self._top1_card.set_subtitle(f"Varian #1 ({top1.case_pct:.1f}% dari total)")
        else:
            self.top5_coverage_value.setText("-")
            self.top_variant_value.setText("-")
            self._top1_card.set_subtitle("Frekuensi varian #1")

        rows = [
            {
                "Varian": f"#{v.variant_id}",
                "Jumlah Case": v.case_count,
                "Persentase (%)": f"{v.case_pct:.2f}%",
                "Panjang Trace": len(v.activities),
                "Urutan Aktivitas": v.format_pattern(max_items=6),
                "_variant_id": v.variant_id,
            }
            for v in self._variants
        ]
        self._full_frame = pd.DataFrame(rows)
        self._apply_search(self.search_input.text())

        self.status_label.setVisible(False)
        self.empty_state.setVisible(False)
        self._set_content_visible(True)

    def _apply_search(self, query: str) -> None:
        if self._full_frame.empty:
            self.variant_model.set_dataframe(
                pd.DataFrame(
                    columns=["Varian", "Jumlah Case", "Persentase (%)", "Panjang Trace", "Urutan Aktivitas"]
                )
            )
            self._show_variant_detail(None)
            return

        q = (query or "").strip().casefold()
        if not q:
            filtered = self._full_frame
        else:
            mask = (
                self._full_frame["Varian"].astype(str).str.casefold().str.contains(q, regex=False)
                | self._full_frame["Urutan Aktivitas"].astype(str).str.casefold().str.contains(q, regex=False)
            )
            filtered = self._full_frame.loc[mask].reset_index(drop=True)

        display = filtered.drop(columns=["_variant_id"], errors="ignore")
        self._visible_variant_ids = filtered["_variant_id"].tolist() if "_variant_id" in filtered.columns else []
        self.variant_model.set_dataframe(display)
        fit_table_columns(self.variant_table, max_width=420)
        if not display.empty:
            self.variant_table.selectRow(0)
            self._show_variant_detail(self._visible_variant_ids[0])
        else:
            self._show_variant_detail(None)

    def _on_variant_selected(self) -> None:
        selection = self.variant_table.selectionModel().selectedRows()
        if not selection:
            self._show_variant_detail(None)
            return
        row = selection[0].row()
        if 0 <= row < len(getattr(self, "_visible_variant_ids", [])):
            self._show_variant_detail(self._visible_variant_ids[row])

    def _show_variant_detail(self, variant_id: int | None) -> None:
        self.steps_list.clear()
        self.cases_list.clear()
        self.open_case_button.setEnabled(False)
        if variant_id is None:
            self.detail_title.setText("Pilih varian di sebelah kiri.")
            self.flow_widget.set_activities(())
            return

        match = next((v for v in self._variants if v.variant_id == variant_id), None)
        if match is None:
            self.detail_title.setText("Varian tidak ditemukan.")
            self.flow_widget.set_activities(())
            return

        self.detail_title.setText(
            f"Varian #{match.variant_id} — {match.case_count:,} case ({match.case_pct:.2f}%)"
        )
        self.flow_widget.set_activities(match.activities)
        for idx, act in enumerate(match.activities, start=1):
            self.steps_list.addItem(f"{idx}. {act}")

        cases = self._variant_cases.get(match.variant_id, [])
        for c_id in cases:
            self.cases_list.addItem(c_id)
        if cases:
            self.cases_list.setCurrentRow(0)
        if match.case_count > len(cases):
            self.cases_list.addItem(f"... (+{match.case_count - len(cases):,} case lainnya)")

    def _on_case_item_selected(self) -> None:
        item = self.cases_list.currentItem()
        text = item.text() if item is not None else ""
        self.open_case_button.setEnabled(bool(text) and not text.startswith("..."))

    def _open_selected_case(self) -> None:
        item = self.cases_list.currentItem()
        if item is None:
            return
        case_id = item.text().strip()
        if case_id and not case_id.startswith("..."):
            self.case_requested.emit(case_id)

    def _clear_display(self) -> None:
        self._variants = []
        self._variant_cases = {}
        self._visible_variant_ids = []
        self._full_frame = pd.DataFrame(
            columns=["Varian", "Jumlah Case", "Persentase (%)", "Panjang Trace", "Urutan Aktivitas"]
        )
        self.total_variants_value.setText("-")
        self.top5_coverage_value.setText("-")
        self.top_variant_value.setText("-")
        self.variant_model.set_dataframe(self._full_frame)
        self.flow_widget.set_activities(())
        self.steps_list.clear()
        self.cases_list.clear()
        self.detail_title.setText("Pilih varian di sebelah kiri.")
        self._set_content_visible(False)
        self.progress_bar.setVisible(False)
