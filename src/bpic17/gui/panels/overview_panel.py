from __future__ import annotations

import pandas as pd
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QTabWidget,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from bpic17.core.overview import build_overview
from bpic17.gui.state import AppState, DatasetStatus
from bpic17.gui.widgets.dataframe_model import DataFrameTableModel
from bpic17.gui.widgets.table_utils import configure_table
from bpic17.gui.widgets.empty_state import EmptyState
from bpic17.gui.widgets.overview_charts import BarChartWidget
from bpic17.gui.widgets.page_header import PageHeader
from bpic17.gui.widgets.scroll_page import use_scroll_page
from bpic17.gui.widgets.section_card import SectionCard
from bpic17.gui.widgets.stat_card import StatCard
from bpic17.gui.workers import AnalysisWorker, WorkerRunner
from bpic17.models import OverviewStats


class OverviewPanel(QWidget):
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
        self._computing_df: pd.DataFrame | None = None
        self._failed_df: pd.DataFrame | None = None

        self._build_ui()
        self.state.dataset_changed.connect(self._on_dataset_changed)
        self.state.overview_changed.connect(self._render_overview)
        self._on_dataset_changed()

    @property
    def runner(self) -> WorkerRunner:
        return self._runner

    def _build_ui(self) -> None:
        layout = use_scroll_page(self, content_min_height=920)

        self.header = PageHeader(
            "Statistik Proses",
            "Ringkasan volume case, event, rata-rata cycle time, dan distribusi aktivitas dari log aktif.",
            self,
        )
        layout.addWidget(self.header)

        self.status_label = QLabel(
            "Dataset belum tersedia. Impor dataset melalui halaman Dataset.",
            self,
        )
        self.status_label.setObjectName("mutedText")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)

        self.progress_bar = QProgressBar(self)
        self.progress_bar.setObjectName("overviewProgress")
        self.progress_bar.setRange(0, 0)
        self.progress_bar.setVisible(False)
        self.progress_bar.setFixedHeight(6)
        layout.addWidget(self.progress_bar)

        self.empty_state = EmptyState(
            icon="▥",
            title="Belum ada data untuk diringkas",
            description=(
                "Impor event log di halaman Dataset terlebih dahulu. Statistik Proses "
                "akan menghitung jumlah case, event, durasi, dan distribusi aktivitas secara otomatis."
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

        cases_card = StatCard(
            "Total Case",
            "-",
            icon="◫",
            subtitle="Case unik pada log aktif",
            parent=self.summary_group,
        )
        self.cases_value = cases_card.value_label
        self.cases_value.setObjectName("overviewCasesValue")

        events_card = StatCard(
            "Total Event",
            "-",
            icon="≡",
            subtitle="Seluruh baris kejadian",
            parent=self.summary_group,
        )
        self.events_value = events_card.value_label
        self.events_value.setObjectName("overviewEventsValue")

        mean_card = StatCard(
            "Rata-rata Cycle Time",
            "-",
            icon="◷",
            subtitle="Durasi trace lengkap",
            parent=self.summary_group,
        )
        self.mean_value = mean_card.value_label
        self.mean_value.setObjectName("overviewMeanValue")

        summary_layout.addWidget(cases_card, 1)
        summary_layout.addWidget(events_card, 1)
        summary_layout.addWidget(mean_card, 1)
        summary_layout.addWidget(self._build_date_card(), 2)
        layout.addWidget(self.summary_group)

        self.charts_card = SectionCard(
            "Grafik Proses",
            "Top aktivitas dan histogram durasi case pada log aktif.",
            self,
        )
        charts_layout = QHBoxLayout()
        charts_layout.setContentsMargins(0, 0, 0, 0)
        charts_layout.setSpacing(14)
        self.activity_chart = BarChartWidget(horizontal=True, parent=self.charts_card)
        self.duration_chart = BarChartWidget(
            horizontal=False,
            x_title="Durasi (hari)",
            y_title="Jumlah case",
            parent=self.charts_card,
        )
        activity_column = QVBoxLayout()
        activity_column.setContentsMargins(0, 0, 0, 0)
        activity_column.setSpacing(6)
        activity_title = QLabel("Top 10 Aktivitas", self.charts_card)
        activity_title.setObjectName("captionText")
        activity_column.addWidget(activity_title)
        activity_column.addWidget(self.activity_chart, 1)
        duration_column = QVBoxLayout()
        duration_column.setContentsMargins(0, 0, 0, 0)
        duration_column.setSpacing(6)
        duration_title = QLabel("Histogram Durasi Case (hari)", self.charts_card)
        duration_title.setObjectName("captionText")
        duration_column.addWidget(duration_title)
        duration_column.addWidget(self.duration_chart, 1)
        charts_layout.addLayout(activity_column, 1)
        charts_layout.addLayout(duration_column, 1)
        self.charts_card.add_layout(charts_layout)
        layout.addWidget(self.charts_card)

        self.detail_card = SectionCard(
            "Rincian Proses",
            "Distribusi aktivitas dan durasi setiap case pada log aktif.",
            self,
        )
        self.tables_tabs = QTabWidget(self.detail_card)
        self.tables_tabs.setObjectName("overviewTables")
        self.tables_tabs.setMinimumHeight(380)

        self.activity_model = DataFrameTableModel(parent=self)
        self.activity_table = QTableView(self)
        self.activity_table.setObjectName("activityTable")
        self.activity_table.setModel(self.activity_model)
        configure_table(self.activity_table, sortable=True)

        self.duration_model = DataFrameTableModel(parent=self)
        self.duration_table = QTableView(self)
        self.duration_table.setObjectName("durationTable")
        self.duration_table.setModel(self.duration_model)
        configure_table(self.duration_table, sortable=True)

        self.tables_tabs.addTab(self.activity_table, "Frekuensi Aktivitas")
        self.tables_tabs.addTab(self.duration_table, "Durasi Case")
        self.detail_card.add_widget(self.tables_tabs, 1)
        layout.addWidget(self.detail_card, 1)

        self.summary_group.setVisible(False)
        self.charts_card.setVisible(False)
        self.detail_card.setVisible(False)

    def _build_date_card(self) -> QWidget:
        card = QWidget(self)
        card.setObjectName("statCard")
        card.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self._date_card = card
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(14, 12, 14, 12)
        card_layout.setSpacing(4)

        label_row = QHBoxLayout()
        label_row.setContentsMargins(0, 0, 0, 0)
        label_row.setSpacing(6)
        icon = QLabel("◷", card)
        icon.setObjectName("statIcon")
        label_row.addWidget(icon)
        label = QLabel("Rentang Waktu Log", card)
        label.setObjectName("statLabel")
        label_row.addWidget(label)
        label_row.addStretch(1)
        card_layout.addLayout(label_row)

        time_row = QHBoxLayout()
        time_row.setContentsMargins(0, 0, 0, 0)
        time_row.setSpacing(6)
        self.start_value = QLabel("-", card)
        self.start_value.setObjectName("overviewStartValue")
        arrow = QLabel("–", card)
        arrow.setObjectName("statValue")
        self.end_value = QLabel("-", card)
        self.end_value.setObjectName("overviewEndValue")
        time_row.addWidget(self.start_value)
        time_row.addWidget(arrow)
        time_row.addWidget(self.end_value)
        time_row.addStretch(1)
        card_layout.addLayout(time_row)

        caption = QLabel("Awal s/d akhir kejadian log", card)
        caption.setObjectName("statSub")
        card_layout.addWidget(caption)
        return card

    def _on_dataset_changed(self) -> None:
        status = self.state.dataset_status
        df = self.state.df

        if df is not None and status in (DatasetStatus.READY, DatasetStatus.LOADING):
            if self.state.overview is not None:
                self._computing_df = None
                self._failed_df = None
                self._render_overview()
                return
            if self._computing_df is df:
                return
            if self._failed_df is df:
                return
            self._compute_overview(df)
            return

        self._computing_df = None
        self._failed_df = None
        self.state.clear_overview()
        self._clear_display()

        if status is DatasetStatus.LOADING:
            message = "Memuat dataset..."
        elif status is DatasetStatus.ERROR:
            message = "Dataset gagal dimuat. Periksa pesan error di halaman Dataset."
        else:
            message = "Dataset belum tersedia. Impor dataset melalui halaman Dataset."
        self.status_label.setText(message)
        self.status_label.setToolTip("")
        self.status_label.setVisible(True)
        self.empty_state.setVisible(status is not DatasetStatus.LOADING)
        self.progress_bar.setVisible(status is DatasetStatus.LOADING)

    def _compute_overview(self, df: pd.DataFrame) -> None:
        self._computing_df = df
        self._failed_df = None
        self.progress_bar.setVisible(True)
        self.status_label.setText("Menghitung overview...")
        self.status_label.setToolTip("")
        self.status_label.setVisible(True)
        self.empty_state.setVisible(False)
        self._set_content_visible(False)

        worker = AnalysisWorker(build_overview, df)
        self._runner.start(
            worker,
            on_finished=lambda result, current=df: self._on_overview_ready(current, result),
            on_error=lambda message, current=df: self._on_overview_error(current, message),
            on_warning=lambda message, current=df: self._on_overview_warning(current, message),
        )

    def _on_overview_ready(self, df: pd.DataFrame, result: object) -> None:
        if self._computing_df is not df:
            return
        if not isinstance(result, OverviewStats):
            self._on_overview_error(df, "Hasil overview tidak valid.")
            return
        self._computing_df = None
        self._failed_df = None
        self.state.set_overview(result)

    def _on_overview_error(self, df: pd.DataFrame, message: str) -> None:
        if self._computing_df is not df:
            return
        self._computing_df = None
        self._failed_df = df
        self._clear_display()
        lines = message.strip().splitlines()
        last_line = lines[-1] if lines else "Terjadi kesalahan."
        self.status_label.setText(f"Gagal menghitung overview: {last_line}")
        self.status_label.setToolTip(message)
        self.status_label.setVisible(True)
        self.status_label.setProperty("role", "danger")
        self.empty_state.setVisible(False)

    def _on_overview_warning(self, df: pd.DataFrame, message: str) -> None:
        if self._computing_df is not df:
            return
        self.status_label.setText(f"Peringatan overview: {message}")
        self.status_label.setToolTip(message)
        self.status_label.setVisible(True)
        self.status_label.setProperty("role", "warning")

    def _render_overview(self) -> None:
        overview = self.state.overview
        if overview is None:
            return

        self._computing_df = None
        self._failed_df = None
        self.cases_value.setText(f"{overview.n_cases:,}")
        self.events_value.setText(f"{overview.n_events:,}")
        self.mean_value.setText(self._format_days(overview.mean_cycle_days))
        self.start_value.setText(self._format_short_date(overview.start_time))
        self.end_value.setText(self._format_short_date(overview.end_time))
        full_start = self._format_timestamp(overview.start_time)
        full_end = self._format_timestamp(overview.end_time)
        full_range = f"{full_start} – {full_end}" if full_start != "-" and full_end != "-" else ""
        self._date_card.setToolTip(full_range)
        self.start_value.setToolTip(full_start)
        self.end_value.setToolTip(full_end)

        activity_frame = (
            overview.activity_counts.rename_axis("activity").reset_index(name="count")
        )
        self.activity_model.set_dataframe(activity_frame)
        self.duration_model.set_dataframe(overview.case_durations)
        self._render_charts(overview)

        self._set_content_visible(True)
        self.empty_state.setVisible(False)
        self.progress_bar.setVisible(False)
        self.status_label.setText("")
        self.status_label.setToolTip("")
        self.status_label.setVisible(False)
        self.status_label.setProperty("role", "")

    def _clear_display(self) -> None:
        self.cases_value.setText("-")
        self.events_value.setText("-")
        self.mean_value.setText("-")
        self.start_value.setText("-")
        self.end_value.setText("-")
        self._date_card.setToolTip("")
        self.start_value.setToolTip("")
        self.end_value.setToolTip("")
        self.activity_model.set_dataframe(pd.DataFrame(columns=["activity", "count"]))
        self.duration_model.set_dataframe(
            pd.DataFrame(columns=["case_id", "duration_days"])
        )
        self.activity_chart.set_data([], [])
        self.duration_chart.set_data([], [])
        self._set_content_visible(False)
        self.progress_bar.setVisible(False)

    def _render_charts(self, overview: OverviewStats) -> None:
        activity = overview.activity_counts.head(10)
        self.activity_chart.set_data(
            [str(label) for label in activity.index],
            [float(value) for value in activity.to_numpy()],
        )

        durations = pd.to_numeric(
            overview.case_durations.get("duration_days"),
            errors="coerce",
        ).dropna()
        bins = [0, 1, 7, 14, 30, 60, 90, 180, 365, float("inf")]
        labels = ["0-1", "1-7", "7-14", "14-30", "30-60", "60-90", "90-180", "180-365", ">365"]
        if durations.empty:
            self.duration_chart.set_data([], [])
        else:
            binned = pd.cut(durations, bins=bins, labels=labels, right=False)
            counts = binned.value_counts(sort=False)
            self.duration_chart.set_data(
                [str(label) for label in counts.index],
                [float(value) for value in counts.to_numpy()],
            )

    def refresh_theme(self) -> None:
        self.activity_chart.refresh_theme()
        self.duration_chart.refresh_theme()

    def _set_content_visible(self, visible: bool) -> None:
        self.summary_group.setVisible(visible)
        self.charts_card.setVisible(visible)
        self.detail_card.setVisible(visible)
        self.tables_tabs.setVisible(visible)

    @staticmethod
    def _format_days(value: float | None) -> str:
        if value is None or pd.isna(value):
            return "-"
        return f"{value:,.2f} hari"

    @staticmethod
    def _format_short_date(value: pd.Timestamp | None) -> str:
        if value is None or pd.isna(value):
            return "-"
        ts = pd.Timestamp(value)
        return f"{ts.day} {ts.strftime('%b')} {ts.year}"

    @staticmethod
    def _format_timestamp(value: pd.Timestamp | None) -> str:
        if value is None or pd.isna(value):
            return "-"
        return pd.Timestamp(value).strftime('%Y-%m-%d %H:%M:%S')
