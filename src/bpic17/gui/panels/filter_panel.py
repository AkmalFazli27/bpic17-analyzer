"""General-Purpose Process Mining Filter Panel inspired by Disco interaction model."""
from __future__ import annotations

import pandas as pd
from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QSizePolicy,
    QSpinBox,
    QStackedWidget,
    QTabWidget,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from bpic17 import config
from bpic17.filters import (
    AttributeFilter,
    EndpointsFilter,
    EngineResult,
    FilterEngine,
    FollowerFilter,
    PerformanceFilter,
    TimeframeFilter,
    VariationFilter,
    extract_variants,
)
from bpic17.gui.state import AppState, DatasetStatus
from bpic17.gui.widgets.dataframe_model import DataFrameTableModel
from bpic17.gui.widgets.table_utils import configure_table, fit_table_columns
from bpic17.gui.widgets.empty_state import EmptyState
from bpic17.gui.widgets.page_header import PageHeader
from bpic17.gui.widgets.scroll_page import use_scroll_page
from bpic17.gui.widgets.section_card import SectionCard
from bpic17.gui.widgets.stat_card import StatCard
from bpic17.gui.workers import AnalysisWorker, WorkerRunner

FILTER_TYPE_TIPS = (
    "Saring berdasarkan nilai sebuah atribut, di level case atau event.",
    "Batasi event berdasarkan rentang waktu tertentu.",
    "Saring case berdasarkan durasi atau jumlah event.",
    "Pertahankan case yang dimulai dan/atau berakhir dengan aktivitas tertentu.",
    "Pertahankan atau buang case berdasarkan relasi antar aktivitas.",
    "Pilih varian trace yang ingin dipertahankan atau dibuang.",
)


class FilterPanel(QWidget):
    """General-purpose interactive process mining filter panel."""

    dataset_requested = Signal()

    def __init__(
        self,
        state: AppState | None = None,
        runner: WorkerRunner | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.state = state if state is not None else AppState(self)
        self.runner = runner if runner is not None else WorkerRunner(self)
        self.local_engine = FilterEngine()
        self._cached_variants: list = []

        self._build_ui()
        self.state.dataset_changed.connect(self._on_dataset_changed)
        self.state.filters_changed.connect(self._sync_active_filters)
        self._on_dataset_changed()

    def _build_ui(self) -> None:
        main_layout = use_scroll_page(
            self,
            content_min_height=900,
            margins=(20, 16, 20, 16),
            spacing=12,
        )

        self.header = PageHeader(
            "Filter Event Log",
            "1) Pilih jenis filter di kiri dan klik Tambah, 2) atur urutan pipeline di kanan, 3) klik Terapkan ke Analisis agar seluruh halaman memakai log terfilter.",
            self,
        )
        main_layout.addWidget(self.header)

        self.empty_state = EmptyState(
            icon="▽",
            title="Belum ada event log untuk difilter",
            description=(
                "Impor dataset terlebih dahulu, lalu tambahkan filter di kolom "
                "kiri dan periksa hasilnya sebelum diterapkan."
            ),
            action_text="Buka halaman Dataset",
            parent=self,
        )
        self.empty_state.action_clicked.connect(self.dataset_requested)
        main_layout.addWidget(self.empty_state)

        self.kpi_row_widget = QWidget(self)
        kpi_row = QHBoxLayout(self.kpi_row_widget)
        kpi_row.setContentsMargins(0, 0, 0, 0)
        kpi_row.setSpacing(10)

        cases_card = StatCard(
            "Case Retention",
            "-",
            icon="◫",
            subtitle="Case setelah / sebelum filter",
            parent=self.kpi_row_widget,
        )
        self.cases_retention_val = cases_card.value_label
        events_card = StatCard(
            "Event Retention",
            "-",
            icon="≡",
            subtitle="Event setelah / sebelum filter",
            parent=self.kpi_row_widget,
        )
        self.events_retention_val = events_card.value_label
        count_card = StatCard(
            "Filter Aktif",
            "0 Filter",
            icon="▽",
            subtitle="Diterapkan berurutan (AND)",
            parent=self.kpi_row_widget,
        )
        self.filter_count_val = count_card.value_label
        activities_card = StatCard(
            "Aktivitas Unik",
            "-",
            icon="◈",
            subtitle="Jumlah aktivitas unik",
            parent=self.kpi_row_widget,
        )
        self.unique_activities_val = activities_card.value_label
        variants_card = StatCard(
            "Varian Proses",
            "-",
            icon="⋔",
            subtitle="Jumlah process variant",
            parent=self.kpi_row_widget,
        )
        self.variants_count_val = variants_card.value_label
        kpi_row.addWidget(cases_card, 1)
        kpi_row.addWidget(events_card, 1)
        kpi_row.addWidget(activities_card, 1)
        kpi_row.addWidget(variants_card, 1)
        kpi_row.addWidget(count_card, 1)
        main_layout.addWidget(self.kpi_row_widget)

        self.progress_bar = QProgressBar(self)
        self.progress_bar.setRange(0, 0)
        self.progress_bar.setVisible(False)
        self.progress_bar.setFixedHeight(6)
        main_layout.addWidget(self.progress_bar)

        self.workspace = QWidget(self)
        workspace_layout = QVBoxLayout(self.workspace)
        workspace_layout.setContentsMargins(0, 0, 0, 0)
        workspace_layout.setSpacing(12)

        self.top_row = QWidget(self.workspace)
        self.top_row.setMinimumHeight(370)
        self.top_layout = QGridLayout(self.top_row)
        self.top_layout.setContentsMargins(0, 0, 0, 0)
        self.top_layout.setSpacing(12)
        self._top_layout_wide = True
        top_row = self.top_row

        # ------------------------------------------------------------------
        # Left: add filter
        # ------------------------------------------------------------------
        self.add_card = SectionCard(
            "Tambah filter",
            "Pilih jenis filter, lengkapi parameter, lalu tambahkan ke pipeline.",
            top_row,
        )

        type_row = QHBoxLayout()
        type_row.setContentsMargins(0, 0, 0, 0)
        type_row.setSpacing(8)
        type_label = QLabel("Jenis filter", self.add_card)
        type_label.setObjectName("mutedText")
        type_row.addWidget(type_label)
        self.filter_type_combo = QComboBox(self.add_card)
        self.filter_type_combo.addItems([
            "Attribute Filter",
            "Timeframe Filter",
            "Performance Filter",
            "Endpoints Filter",
            "Follower Filter",
            "Variation Filter",
        ])
        for index, tip in enumerate(FILTER_TYPE_TIPS):
            self.filter_type_combo.setItemData(
                index, tip, Qt.ItemDataRole.ToolTipRole
            )
        self.filter_type_combo.currentIndexChanged.connect(
            self._on_filter_type_changed
        )
        type_row.addWidget(self.filter_type_combo, 1)
        self.add_card.add_layout(type_row)

        self.param_stack = QStackedWidget(self.add_card)
        self._build_attribute_form()
        self._build_timeframe_form()
        self._build_performance_form()
        self._build_endpoints_form()
        self._build_follower_form()
        self._build_variation_form()
        self.add_card.add_widget(self.param_stack)

        self.add_filter_btn = QPushButton("Tambah ke Pipeline", self.add_card)
        self.add_filter_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.add_filter_btn.setToolTip("Tambahkan konfigurasi filter saat ini")
        self.add_filter_btn.clicked.connect(self._on_add_filter_clicked)
        self.add_card.add_widget(self.add_filter_btn)

        tip = QLabel(
            "Tip: beberapa filter diterapkan berurutan (AND). "
            "Gunakan pratinjau di bawah untuk memeriksa hasilnya.",
            self.add_card,
        )
        tip.setObjectName("captionText")
        tip.setWordWrap(True)
        self.add_card.add_widget(tip)
        self.add_card.add_widget(QWidget(self.add_card), 1)

        # ------------------------------------------------------------------
        # Right: active filters + summary + actions
        # ------------------------------------------------------------------
        self.active_card = SectionCard(
            "Filter aktif",
            "Urutan penerapan dari atas ke bawah.",
            top_row,
        )
        self.active_filters_list = QListWidget(self.active_card)
        self.active_filters_list.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )
        self.active_filters_list.setMinimumHeight(100)
        self.active_filters_list.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        self.active_card.add_widget(self.active_filters_list, 1)

        list_actions = QHBoxLayout()
        list_actions.setContentsMargins(0, 0, 0, 0)
        list_actions.setSpacing(8)
        self.remove_filter_btn = QPushButton("Hapus Terpilih", self.active_card)
        self.remove_filter_btn.setToolTip("Hapus filter yang dipilih dari pipeline")
        self.remove_filter_btn.clicked.connect(self._on_remove_filter_clicked)
        list_actions.addWidget(self.remove_filter_btn)
        self.clear_filters_btn = QPushButton("Bersihkan Semua", self.active_card)
        self.clear_filters_btn.setProperty("variant", "danger")
        self.clear_filters_btn.setToolTip("Kosongkan seluruh pipeline filter")
        self.clear_filters_btn.clicked.connect(self._on_clear_filters_clicked)
        list_actions.addWidget(self.clear_filters_btn)
        list_actions.addStretch(1)
        self.active_card.add_layout(list_actions)

        summary_box = QWidget(self.active_card)
        summary_box.setObjectName("filterSummaryBox")
        summary_layout = QVBoxLayout(summary_box)
        summary_layout.setContentsMargins(10, 8, 10, 8)
        summary_layout.setSpacing(2)
        self.summary_label = QLabel("-", summary_box)
        self.summary_label.setObjectName("sectionTitle")
        self.summary_label.setWordWrap(True)
        self.summary_caption = QLabel(
            "Belum ada log yang difilter.", summary_box
        )
        self.summary_caption.setObjectName("captionText")
        self.summary_caption.setWordWrap(True)
        summary_layout.addWidget(self.summary_label)
        summary_layout.addWidget(self.summary_caption)
        self.active_card.add_widget(summary_box)

        action_bar = QHBoxLayout()
        action_bar.setContentsMargins(0, 0, 0, 0)
        action_bar.setSpacing(8)
        self.apply_btn = QPushButton("Terapkan Filter", self.active_card)
        self.apply_btn.setProperty("variant", "primary")
        self.apply_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.apply_btn.setToolTip("Terapkan seluruh pipeline ke event log")
        self.apply_btn.clicked.connect(self._on_apply_clicked)
        action_bar.addWidget(self.apply_btn, 2)

        self.reset_all_btn = QPushButton("Reset ke Asli", self.active_card)
        self.reset_all_btn.setProperty("variant", "danger")
        self.reset_all_btn.setToolTip("Hapus semua filter dan kembalikan log asli")
        self.reset_all_btn.clicked.connect(self._on_reset_all_clicked)
        action_bar.addWidget(self.reset_all_btn, 1)
        self.active_card.add_layout(action_bar)

        self.add_card.setMaximumHeight(440)
        self.active_card.setMaximumHeight(440)
        self._apply_top_layout(True)
        workspace_layout.addWidget(self.top_row)

        # ------------------------------------------------------------------
        # Bottom: preview + audit
        # ------------------------------------------------------------------
        self.preview_card = SectionCard(
            "Pratinjau & audit",
            "Periksa sampel event log terfilter dan ringkasan tiap langkah.",
            self.workspace,
        )
        self.tabs = QTabWidget(self.preview_card)

        self.preview_table = QTableView(self.tabs)
        self.preview_model = DataFrameTableModel(parent=self)
        self.preview_table.setModel(self.preview_model)
        configure_table(self.preview_table, stretch=False, sortable=True)
        self.tabs.addTab(self.preview_table, "Pratinjau Event Log")

        self.audit_table = QTableView(self.tabs)
        self.audit_model = DataFrameTableModel(parent=self)
        self.audit_table.setModel(self.audit_model)
        configure_table(self.audit_table)
        self.tabs.addTab(self.audit_table, "Audit Step-by-Step")
        self.preview_card.add_widget(self.tabs, 1)
        self.preview_card.setMinimumHeight(340)
        workspace_layout.addWidget(self.preview_card)
        main_layout.addWidget(self.workspace)

    def resizeEvent(self, event) -> None:  # noqa: N802 (Qt naming)
        super().resizeEvent(event)
        self._apply_top_layout(self.width() >= 1100)

    def showEvent(self, event) -> None:  # noqa: N802 (Qt naming)
        super().showEvent(event)
        self._apply_top_layout(self.width() >= 1100)

    def _apply_top_layout(self, wide: bool) -> None:
        if not hasattr(self, "top_layout"):
            return
        if self.top_layout.count() and self._top_layout_wide == wide:
            return
        self.top_layout.removeWidget(self.add_card)
        self.top_layout.removeWidget(self.active_card)
        if wide:
            self.top_layout.addWidget(self.add_card, 0, 0)
            self.top_layout.addWidget(self.active_card, 0, 1)
            self.top_layout.setColumnStretch(0, 1)
            self.top_layout.setColumnStretch(1, 1)
            self.top_row.setMaximumHeight(440)
        else:
            self.top_layout.addWidget(self.add_card, 0, 0, 1, 2)
            self.top_layout.addWidget(self.active_card, 1, 0, 1, 2)
            self.top_layout.setColumnStretch(0, 1)
            self.top_layout.setColumnStretch(1, 0)
            self.top_row.setMaximumHeight(16777215)
        self._top_layout_wide = wide
        self.top_row.updateGeometry()
        if hasattr(self, "scroll"):
            self.scroll.content_layout.invalidate()
            self.scroll.content.updateGeometry()
            self.scroll.content.adjustSize()

    # ------------------------------------------------------------------
    # Forms
    # ------------------------------------------------------------------

    def _build_attribute_form(self) -> None:
        widget = QWidget()
        form = QFormLayout(widget)
        form.setContentsMargins(0, 0, 0, 0)
        form.setSpacing(6)

        self.attr_col_combo = QComboBox(widget)
        self.attr_col_combo.setToolTip("Kolom atribut yang akan disaring")
        self.attr_col_combo.currentIndexChanged.connect(self._on_attr_col_changed)
        form.addRow("Kolom:", self.attr_col_combo)

        self.attr_op_combo = QComboBox(widget)
        self.attr_op_combo.addItems(["equals", "not_equals", "contains", "starts_with", "between"])
        self.attr_op_combo.setToolTip("Cara nilai dibandingkan dengan target")
        self.attr_op_combo.currentTextChanged.connect(self._on_attr_op_changed)
        form.addRow("Operator:", self.attr_op_combo)

        self.attr_val_combo = QComboBox(widget)
        self.attr_val_combo.setEditable(True)
        self.attr_val_combo.setToolTip("Nilai target (atau batas minimum untuk 'between')")
        form.addRow("Nilai Target:", self.attr_val_combo)

        self.attr_val_max_label = QLabel("Nilai Maksimum:", widget)
        self.attr_val_max_edit = QLineEdit(widget)
        self.attr_val_max_edit.setPlaceholderText("Contoh: 20000")
        self.attr_val_max_edit.setToolTip("Batas maksimum inklusif untuk operator 'between'")
        form.addRow(self.attr_val_max_label, self.attr_val_max_edit)
        self.attr_val_max_label.setVisible(False)
        self.attr_val_max_edit.setVisible(False)

        self.attr_mode_combo = QComboBox(widget)
        self.attr_mode_combo.addItem(
            "Case-level (Pertahankan seluruh trace case)", "case"
        )
        self.attr_mode_combo.addItem(
            "Event-level (Pertahankan event yang cocok saja)", "event"
        )
        self.attr_mode_combo.addItem(
            "Case-level Exclude (Buang case yang cocok)", "exclude_case"
        )
        self.attr_mode_combo.setToolTip(
            "Case-level menyimpan trace utuh; event-level hanya event yang cocok; "
            "Case-level Exclude membuang case yang memenuhi kondisi"
        )
        form.addRow("Mode:", self.attr_mode_combo)

        self.param_stack.addWidget(widget)

    def _build_timeframe_form(self) -> None:
        widget = QWidget()
        form = QFormLayout(widget)
        form.setContentsMargins(0, 0, 0, 0)
        form.setSpacing(6)

        self.time_start_edit = QLineEdit(widget)
        self.time_start_edit.setPlaceholderText("YYYY-MM-DD HH:MM:SS")
        self.time_start_edit.setToolTip("Batas awal rentang waktu")
        form.addRow("Waktu Awal:", self.time_start_edit)

        self.time_end_edit = QLineEdit(widget)
        self.time_end_edit.setPlaceholderText("YYYY-MM-DD HH:MM:SS")
        self.time_end_edit.setToolTip("Batas akhir rentang waktu")
        form.addRow("Waktu Akhir:", self.time_end_edit)

        self.time_mode_combo = QComboBox(widget)
        self.time_mode_combo.addItem(
            "Intersecting (Case memiliki >= 1 event)", "intersecting"
        )
        self.time_mode_combo.addItem(
            "Trim (Hanya simpan event dalam rentang)", "trim"
        )
        self.time_mode_combo.addItem(
            "Complete (Seluruh event case harus dalam rentang)", "complete"
        )
        self.time_mode_combo.addItem(
            "Case dimulai dalam rentang (pertahankan semua event)", "started_in"
        )
        self.time_mode_combo.setToolTip("Cara case diperlakukan terhadap rentang")
        form.addRow("Mode:", self.time_mode_combo)

        self.param_stack.addWidget(widget)

    def _build_performance_form(self) -> None:
        widget = QWidget()
        form = QFormLayout(widget)
        form.setContentsMargins(0, 0, 0, 0)
        form.setSpacing(6)

        dur_row = QHBoxLayout()
        dur_row.setContentsMargins(0, 0, 0, 0)
        self.perf_min_dur = QDoubleSpinBox(widget)
        self.perf_min_dur.setRange(0, 10000)
        self.perf_min_dur.setSpecialValueText("Tidak ada min")
        self.perf_min_dur.setValue(0)
        self.perf_min_dur.setToolTip("Durasi minimum case dalam hari")
        dur_row.addWidget(self.perf_min_dur)

        self.perf_max_dur = QDoubleSpinBox(widget)
        self.perf_max_dur.setRange(0, 10000)
        self.perf_max_dur.setSpecialValueText("Tidak ada max")
        self.perf_max_dur.setValue(0)
        self.perf_max_dur.setToolTip("Durasi maksimum case dalam hari")
        dur_row.addWidget(self.perf_max_dur)
        form.addRow("Durasi (Hari):", dur_row)

        evt_row = QHBoxLayout()
        evt_row.setContentsMargins(0, 0, 0, 0)
        self.perf_min_evt = QSpinBox(widget)
        self.perf_min_evt.setRange(0, 10000)
        self.perf_min_evt.setSpecialValueText("Tidak ada min")
        self.perf_min_evt.setValue(0)
        self.perf_min_evt.setToolTip("Jumlah event minimum per case")
        evt_row.addWidget(self.perf_min_evt)

        self.perf_max_evt = QSpinBox(widget)
        self.perf_max_evt.setRange(0, 10000)
        self.perf_max_evt.setSpecialValueText("Tidak ada max")
        self.perf_max_evt.setValue(0)
        self.perf_max_evt.setToolTip("Jumlah event maksimum per case")
        evt_row.addWidget(self.perf_max_evt)
        form.addRow("Event Count:", evt_row)

        self.param_stack.addWidget(widget)

    def _build_endpoints_form(self) -> None:
        widget = QWidget()
        form = QFormLayout(widget)
        form.setContentsMargins(0, 0, 0, 0)
        form.setSpacing(6)

        self.ep_start_combo = QComboBox(widget)
        self.ep_start_combo.setEditable(True)
        self.ep_start_combo.setToolTip("Aktivitas pertama yang harus ada")
        form.addRow("Aktivitas Awal:", self.ep_start_combo)

        self.ep_end_combo = QComboBox(widget)
        self.ep_end_combo.setEditable(True)
        self.ep_end_combo.setToolTip("Aktivitas terakhir yang harus ada")
        form.addRow("Aktivitas Akhir:", self.ep_end_combo)

        self.param_stack.addWidget(widget)

    def _build_follower_form(self) -> None:
        widget = QWidget()
        form = QFormLayout(widget)
        form.setContentsMargins(0, 0, 0, 0)
        form.setSpacing(6)

        self.foll_act_a = QComboBox(widget)
        self.foll_act_a.setEditable(True)
        self.foll_act_a.setToolTip("Aktivitas sumber (A)")
        form.addRow("Aktivitas Sumber (A):", self.foll_act_a)

        self.foll_rel = QComboBox(widget)
        self.foll_rel.addItem("Directly Follows (A -> B)", "directly_follows")
        self.foll_rel.addItem("Eventually Follows (A ~> B)", "eventually_follows")
        self.foll_rel.setToolTip("Jenis relasi antara A dan B")
        form.addRow("Relasi:", self.foll_rel)

        self.foll_act_b = QComboBox(widget)
        self.foll_act_b.setEditable(True)
        self.foll_act_b.setToolTip("Aktivitas target (B)")
        form.addRow("Aktivitas Target (B):", self.foll_act_b)

        self.foll_mode = QComboBox(widget)
        self.foll_mode.addItem("Include (Simpan case yang memenuhi)", "include")
        self.foll_mode.addItem("Exclude (Buang case yang memenuhi)", "exclude")
        self.foll_mode.setToolTip("Pilih apakah case yang cocok disimpan atau dibuang")
        form.addRow("Aksi:", self.foll_mode)

        self.param_stack.addWidget(widget)

    def _build_variation_form(self) -> None:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        self.variant_mode_combo = QComboBox(widget)
        self.variant_mode_combo.addItem("Include Varian Terpilih", "include")
        self.variant_mode_combo.addItem("Exclude Varian Terpilih", "exclude")
        self.variant_mode_combo.setToolTip("Simpan atau buang varian yang dipilih")
        layout.addWidget(self.variant_mode_combo)

        self.variant_list_widget = QListWidget(widget)
        self.variant_list_widget.setSelectionMode(
            QAbstractItemView.SelectionMode.ExtendedSelection
        )
        self.variant_list_widget.setMaximumHeight(130)
        layout.addWidget(self.variant_list_widget)

        self.param_stack.addWidget(widget)

    # ------------------------------------------------------------------
    # Event Handlers & Data Binding
    # ------------------------------------------------------------------

    def _on_filter_type_changed(self, index: int) -> None:
        self.param_stack.setCurrentIndex(index)

    def _on_attr_op_changed(self, op_text: str) -> None:
        is_between = op_text.strip().lower() == "between"
        self.attr_val_max_label.setVisible(is_between)
        self.attr_val_max_edit.setVisible(is_between)

    def _on_attr_col_changed(self) -> None:
        df = self.state.raw_df
        col = self.attr_col_combo.currentText()
        self.attr_val_combo.clear()
        if df is not None and not df.empty and col in df.columns:
            unique_vals = [str(x) for x in df[col].dropna().unique()[:100]]
            self.attr_val_combo.addItems(unique_vals)

    def _on_dataset_changed(self) -> None:
        df = self.state.raw_df
        has_data = df is not None and not df.empty

        self.empty_state.setVisible(not has_data and self.state.dataset_status is not DatasetStatus.LOADING)
        self.kpi_row_widget.setVisible(has_data)
        self.workspace.setVisible(has_data)
        self.progress_bar.setVisible(self.state.dataset_status is DatasetStatus.LOADING)

        self.add_filter_btn.setEnabled(has_data)
        self.apply_btn.setEnabled(has_data)
        self.reset_all_btn.setEnabled(has_data and self.state.is_filtered)
        self.remove_filter_btn.setEnabled(has_data and bool(self.local_engine.filters))
        self.clear_filters_btn.setEnabled(has_data and bool(self.local_engine.filters))

        if not has_data:
            self._clear_ui()
            return

        # Populate attributes
        current_attr = self.attr_col_combo.currentText()
        self.attr_col_combo.clear()
        cols = [
            c
            for c in df.columns
            if c not in (config.ORDER, config.ORIGINAL_TIMESTAMP)
        ]
        self.attr_col_combo.addItems(cols)
        if current_attr in cols:
            self.attr_col_combo.setCurrentText(current_attr)
        elif config.ACTIVITY in cols:
            self.attr_col_combo.setCurrentText(config.ACTIVITY)

        # Populate activity dropdowns
        activities = []
        if config.ACTIVITY in df.columns:
            activities = sorted(
                df[config.ACTIVITY].dropna().unique().astype(str).tolist()
            )

        for cb in (
            self.ep_start_combo,
            self.ep_end_combo,
            self.foll_act_a,
            self.foll_act_b,
        ):
            curr = cb.currentText()
            cb.clear()
            cb.addItem("")
            cb.addItems(activities)
            if curr in activities:
                cb.setCurrentText(curr)

        # Populate timeframe bounds (prefer original timezone when available)
        ts_col = (
            config.ORIGINAL_TIMESTAMP
            if config.ORIGINAL_TIMESTAMP in df.columns
            else config.TIMESTAMP
        )
        if ts_col in df.columns:
            if ts_col == config.ORIGINAL_TIMESTAMP:
                ts = pd.to_datetime(df[ts_col], errors="coerce").dropna()
            else:
                ts = pd.to_datetime(df[ts_col], errors="coerce", utc=True).dropna()
            if not ts.empty:
                if not self.time_start_edit.text():
                    self.time_start_edit.setText(
                        ts.min().strftime("%Y-%m-%d %H:%M:%S")
                    )
                if not self.time_end_edit.text():
                    self.time_end_edit.setText(
                        ts.max().strftime("%Y-%m-%d %H:%M:%S")
                    )

        # Populate variants
        self._refresh_variants_list(df)

        # Render preview and retention
        self._render_current_preview()

    def _refresh_variants_list(self, df: pd.DataFrame) -> None:
        self.variant_list_widget.clear()
        _, variants = extract_variants(df)
        self._cached_variants = variants[:30]  # top 30 variants
        for v in self._cached_variants:
            item = QListWidgetItem(
                f"Varian #{v.variant_id} ({v.case_count:,} case, "
                f"{v.case_pct:.1f}%): {v.format_pattern()}"
            )
            item.setData(Qt.ItemDataRole.UserRole, v.variant_id)
            self.variant_list_widget.addItem(item)

    def _on_add_filter_clicked(self) -> None:
        idx = self.filter_type_combo.currentIndex()
        new_filter = None

        try:
            if idx == 0:  # Attribute
                col = self.attr_col_combo.currentText()
                op = self.attr_op_combo.currentText()
                val = self.attr_val_combo.currentText()
                val_max = self.attr_val_max_edit.text().strip() or None
                mode = self.attr_mode_combo.currentData() or "case"
                if not col or not val:
                    QMessageBox.warning(
                        self, "Validasi", "Pilih kolom dan masukkan nilai target."
                    )
                    return
                if op == "between" and not val_max:
                    QMessageBox.warning(
                        self,
                        "Validasi",
                        "Masukkan nilai minimum dan maksimum untuk operator 'between'.",
                    )
                    return
                new_filter = AttributeFilter(
                    attribute=col,
                    operator=op,
                    value=val,
                    mode=mode,
                    value_max=val_max,
                )

            elif idx == 1:  # Timeframe
                s_txt = self.time_start_edit.text().strip() or None
                e_txt = self.time_end_edit.text().strip() or None
                mode = self.time_mode_combo.currentData() or "intersecting"
                new_filter = TimeframeFilter(
                    start_date=s_txt, end_date=e_txt, mode=mode
                )

            elif idx == 2:  # Performance
                min_d = self.perf_min_dur.value() if self.perf_min_dur.value() > 0 else None
                max_d = self.perf_max_dur.value() if self.perf_max_dur.value() > 0 else None
                min_e = self.perf_min_evt.value() if self.perf_min_evt.value() > 0 else None
                max_e = self.perf_max_evt.value() if self.perf_max_evt.value() > 0 else None
                new_filter = PerformanceFilter(
                    min_duration_days=min_d,
                    max_duration_days=max_d,
                    min_events=min_e,
                    max_events=max_e,
                )

            elif idx == 3:  # Endpoints
                start_act = self.ep_start_combo.currentText().strip() or None
                end_act = self.ep_end_combo.currentText().strip() or None
                if not start_act and not end_act:
                    QMessageBox.warning(
                        self,
                        "Validasi",
                        "Pilih minimal aktivitas awal atau aktivitas akhir.",
                    )
                    return
                new_filter = EndpointsFilter(
                    start_activity=start_act, end_activity=end_act
                )

            elif idx == 4:  # Follower
                act_a = self.foll_act_a.currentText().strip()
                act_b = self.foll_act_b.currentText().strip()
                rel = self.foll_rel.currentData() or "directly_follows"
                mode = self.foll_mode.currentData() or "include"
                if not act_a or not act_b:
                    QMessageBox.warning(
                        self, "Validasi", "Pilih Aktivitas A dan Aktivitas B."
                    )
                    return
                new_filter = FollowerFilter(
                    activity_a=act_a,
                    activity_b=act_b,
                    relation=rel,
                    mode=mode,
                )

            elif idx == 5:  # Variation
                selected_items = self.variant_list_widget.selectedItems()
                if not selected_items:
                    QMessageBox.warning(
                        self, "Validasi", "Pilih minimal satu varian dari daftar."
                    )
                    return
                v_ids = [
                    item.data(Qt.ItemDataRole.UserRole)
                    for item in selected_items
                ]
                mode = self.variant_mode_combo.currentData() or "include"
                new_filter = VariationFilter(
                    selected_variant_ids=v_ids, mode=mode
                )

        except Exception as exc:
            QMessageBox.critical(
                self, "Kesalahan Filter", f"Parameter tidak valid: {exc}"
            )
            return

        if new_filter is not None:
            self.local_engine.add_filter(new_filter)
            self._sync_active_filters()

    def _sync_active_filters(self) -> None:
        self.active_filters_list.clear()
        for f in self.local_engine.filters:
            item = QListWidgetItem(f.describe())
            item.setData(Qt.ItemDataRole.UserRole, f.id)
            item.setToolTip(f.describe())
            self.active_filters_list.addItem(item)

            row = QWidget(self.active_filters_list)
            row.setObjectName("activeFilterRow")
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(6, 2, 6, 2)
            row_layout.setSpacing(8)
            text = QLabel(f.describe(), row)
            text.setObjectName("valueText")
            text.setWordWrap(True)
            text.setMinimumWidth(0)
            text.setSizePolicy(
                QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred
            )
            row_layout.addWidget(text, 1)
            remove = QPushButton("Hapus", row)
            remove.setObjectName("removeFilterButton")
            remove.setToolTip("Hapus filter ini dari pipeline")
            remove.setCursor(Qt.CursorShape.PointingHandCursor)
            remove.setFixedWidth(56)
            remove.clicked.connect(
                lambda _checked=False, filter_id=f.id: self._remove_filter_by_id(
                    filter_id
                )
            )
            row_layout.addWidget(remove)
            self.active_filters_list.setItemWidget(item, row)
            item.setSizeHint(QSize(0, 48))

        self.filter_count_val.setText(f"{len(self.local_engine.filters)} Filter")
        self.remove_filter_btn.setEnabled(
            bool(self.local_engine.filters) and self.state.raw_df is not None
        )
        self.clear_filters_btn.setEnabled(
            bool(self.local_engine.filters) and self.state.raw_df is not None
        )
        self.reset_all_btn.setEnabled(
            self.state.is_filtered or len(self.local_engine.filters) > 0
        )
        self._update_summary()

    def _remove_filter_by_id(self, filter_id: str) -> None:
        self.local_engine.remove_filter(filter_id)
        self._sync_active_filters()

    def _on_remove_filter_clicked(self) -> None:
        row = self.active_filters_list.currentRow()
        if row >= 0:
            self.local_engine.remove_filter(row)
            self._sync_active_filters()

    def _on_clear_filters_clicked(self) -> None:
        self.local_engine.clear_filters()
        self._sync_active_filters()

    def _on_apply_clicked(self) -> None:
        if self.state.raw_df is None:
            return

        self.progress_bar.setVisible(True)
        self.apply_btn.setEnabled(False)
        self.add_filter_btn.setEnabled(False)

        # Worker for non-blocking execution on big log
        def _task():
            return self.local_engine.apply(self.state.raw_df)

        worker = AnalysisWorker(_task)
        self.runner.start(
            worker,
            on_finished=self._on_filtering_finished,
            on_error=self._on_filtering_error,
        )

    def _on_filtering_finished(self, result: object) -> None:
        self.progress_bar.setVisible(False)
        self.apply_btn.setEnabled(self.state.raw_df is not None)
        self.add_filter_btn.setEnabled(self.state.raw_df is not None)
        if not isinstance(result, EngineResult):
            return

        # Update AppState
        self.state.apply_filters(self.local_engine)
        self._render_engine_result(result)

    def _on_filtering_error(self, err_msg: str) -> None:
        self.progress_bar.setVisible(False)
        self.apply_btn.setEnabled(self.state.raw_df is not None)
        self.add_filter_btn.setEnabled(self.state.raw_df is not None)
        QMessageBox.critical(
            self,
            "Gagal Menerapkan Filter",
            f"Terjadi kesalahan saat memfilter log:\n{err_msg}",
        )

    def _on_reset_all_clicked(self) -> None:
        self.local_engine.clear_filters()
        self.state.reset_filters()
        self._sync_active_filters()
        self._render_current_preview()

    def _render_current_preview(self) -> None:
        df = self.state.df
        raw_df = self.state.raw_df
        if df is None or raw_df is None or df.empty:
            self._clear_ui()
            return

        n_cases = (
            df[config.CASE_ID].dropna().nunique()
            if config.CASE_ID in df.columns
            else 0
        )
        raw_cases = (
            raw_df[config.CASE_ID].dropna().nunique()
            if config.CASE_ID in raw_df.columns
            else 0
        )
        n_events = len(df)
        raw_events = len(raw_df)

        case_pct = round((n_cases / raw_cases) * 100, 1) if raw_cases > 0 else 100.0
        evt_pct = round((n_events / raw_events) * 100, 1) if raw_events > 0 else 100.0

        self.cases_retention_val.setText(
            f"{n_cases:,} / {raw_cases:,} ({case_pct}%)"
        )
        self.events_retention_val.setText(
            f"{n_events:,} / {raw_events:,} ({evt_pct}%)"
        )
        self._update_activity_and_variant_kpis(df)
        self._set_summary(n_cases, raw_cases, case_pct, n_events, raw_events, evt_pct)

        # Preview table (first 200 rows for fast responsiveness)
        self._set_preview_dataframe(df.head(200))

    def _update_activity_and_variant_kpis(self, df: pd.DataFrame) -> None:
        if df.empty:
            self.unique_activities_val.setText("0")
            self.variants_count_val.setText("0")
            return
        n_acts = (
            int(df[config.ACTIVITY].dropna().nunique())
            if config.ACTIVITY in df.columns
            else 0
        )
        _, variants = extract_variants(df)
        self.unique_activities_val.setText(f"{n_acts:,}")
        self.variants_count_val.setText(f"{len(variants):,}")

    def _set_preview_dataframe(self, df: pd.DataFrame) -> None:
        if df.empty:
            self.preview_model.set_dataframe(df)
            return
        priority = [
            c
            for c in (
                config.CASE_ID,
                config.ACTIVITY,
                config.TIMESTAMP,
                config.RESOURCE,
                "org:group",
                config.LIFECYCLE,
            )
            if c in df.columns
        ]
        excluded = set(priority) | {config.ORDER, config.ORIGINAL_TIMESTAMP}
        rest = [c for c in df.columns if c not in excluded]
        self.preview_model.set_dataframe(df.loc[:, priority + rest])
        fit_table_columns(self.preview_table, max_width=280)

    def _render_engine_result(self, result: EngineResult) -> None:
        self.cases_retention_val.setText(
            f"{result.final_cases:,} / {result.initial_cases:,} "
            f"({result.case_retention_pct}%)"
        )
        self.events_retention_val.setText(
            f"{result.final_events:,} / {result.initial_events:,} "
            f"({result.event_retention_pct}%)"
        )
        self._update_activity_and_variant_kpis(result.filtered_df)
        self._set_summary(
            result.final_cases,
            result.initial_cases,
            result.case_retention_pct,
            result.final_events,
            result.initial_events,
            result.event_retention_pct,
        )

        # Update preview table
        self._set_preview_dataframe(result.filtered_df.head(200))

        # Build Audit step-by-step DataFrame
        audit_rows = []
        for i, step in enumerate(result.step_summaries, start=1):
            audit_rows.append({
                "Step": f"#{i}",
                "Filter": step.filter_name,
                "Konfigurasi": step.description,
                "Cases In": f"{step.input_cases:,}",
                "Cases Out": f"{step.output_cases:,}",
                "Case Ret (%)": f"{step.case_retention_pct:.1f}%",
                "Events In": f"{step.input_events:,}",
                "Events Out": f"{step.output_events:,}",
                "Event Ret (%)": f"{step.event_retention_pct:.1f}%",
            })
        self.audit_model.set_dataframe(pd.DataFrame(audit_rows))

    def _set_summary(
        self,
        n_cases: int,
        raw_cases: int,
        case_pct: float,
        n_events: int,
        raw_events: int,
        evt_pct: float,
    ) -> None:
        self.summary_label.setText(
            f"{n_cases:,} dari {raw_cases:,} case ({case_pct:.0f}%)"
        )
        self.summary_caption.setText(
            f"{n_events:,} dari {raw_events:,} event ({evt_pct:.0f}%) "
            "setelah filter diterapkan."
        )

    def _update_summary(self) -> None:
        df = self.state.df
        raw_df = self.state.raw_df
        if df is None or raw_df is None or df.empty:
            return
        n_cases = (
            df[config.CASE_ID].dropna().nunique()
            if config.CASE_ID in df.columns
            else 0
        )
        raw_cases = (
            raw_df[config.CASE_ID].dropna().nunique()
            if config.CASE_ID in raw_df.columns
            else 0
        )
        case_pct = round((n_cases / raw_cases) * 100, 1) if raw_cases > 0 else 100.0
        evt_pct = round((len(df) / len(raw_df)) * 100, 1) if len(raw_df) > 0 else 100.0
        self._set_summary(
            n_cases, raw_cases, case_pct, len(df), len(raw_df), evt_pct
        )

    def _clear_ui(self) -> None:
        self.cases_retention_val.setText("-")
        self.events_retention_val.setText("-")
        self.unique_activities_val.setText("-")
        self.variants_count_val.setText("-")
        self.filter_count_val.setText("0 Filter")
        self.summary_label.setText("-")
        self.summary_caption.setText("Belum ada log yang difilter.")
        self.remove_filter_btn.setEnabled(False)
        self.clear_filters_btn.setEnabled(False)
        self.preview_model.set_dataframe(pd.DataFrame())
        self.audit_model.set_dataframe(pd.DataFrame())
