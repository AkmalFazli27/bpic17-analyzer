from __future__ import annotations

import pandas as pd
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFormLayout,
    QGroupBox,
    QHeaderView,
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
from bpic17.gui.workers import AnalysisWorker, WorkerRunner
from bpic17.models import OverviewStats


class OverviewPanel(QWidget):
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
        layout = QVBoxLayout(self)

        title = QLabel("Overview", self)
        title_font = title.font()
        title_font.setPointSize(title_font.pointSize() + 4)
        title_font.setBold(True)
        title.setFont(title_font)
        layout.addWidget(title)

        description = QLabel(
            "Ringkasan statistik dari dataset yang sedang aktif.",
            self,
        )
        description.setWordWrap(True)
        layout.addWidget(description)

        self.status_label = QLabel(
            "Dataset belum tersedia. Impor dataset melalui halaman Dataset.",
            self,
        )
        self.status_label.setObjectName("overviewStatus")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)

        self.progress_bar = QProgressBar(self)
        self.progress_bar.setObjectName("overviewProgress")
        self.progress_bar.setRange(0, 0)
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)

        self.summary_group = QGroupBox("Ringkasan", self)
        summary_form = QFormLayout(self.summary_group)

        self.cases_value = QLabel("-", self.summary_group)
        self.cases_value.setObjectName("overviewCasesValue")
        self.events_value = QLabel("-", self.summary_group)
        self.events_value.setObjectName("overviewEventsValue")
        self.mean_value = QLabel("-", self.summary_group)
        self.mean_value.setObjectName("overviewMeanValue")
        self.start_value = QLabel("-", self.summary_group)
        self.start_value.setObjectName("overviewStartValue")
        self.end_value = QLabel("-", self.summary_group)
        self.end_value.setObjectName("overviewEndValue")

        summary_form.addRow("Total Cases:", self.cases_value)
        summary_form.addRow("Total Events:", self.events_value)
        summary_form.addRow("Mean Cycle Time:", self.mean_value)
        summary_form.addRow("Start Time:", self.start_value)
        summary_form.addRow("End Time:", self.end_value)
        layout.addWidget(self.summary_group)

        self.tables_tabs = QTabWidget(self)
        self.tables_tabs.setObjectName("overviewTables")

        self.activity_model = DataFrameTableModel(parent=self)
        self.activity_table = QTableView(self)
        self.activity_table.setObjectName("activityTable")
        self.activity_table.setModel(self.activity_model)
        self.activity_table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )
        self.activity_table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )
        self.activity_table.setAlternatingRowColors(True)
        self.activity_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )

        self.duration_model = DataFrameTableModel(parent=self)
        self.duration_table = QTableView(self)
        self.duration_table.setObjectName("durationTable")
        self.duration_table.setModel(self.duration_model)
        self.duration_table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )
        self.duration_table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )
        self.duration_table.setAlternatingRowColors(True)
        self.duration_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )

        self.tables_tabs.addTab(
            self.activity_table,
            "Frekuensi Aktivitas",
        )
        self.tables_tabs.addTab(
            self.duration_table,
            "Durasi Case",
        )
        layout.addWidget(self.tables_tabs, 1)

        self.summary_group.setVisible(False)
        self.tables_tabs.setVisible(False)

    def _on_dataset_changed(self) -> None:
        status = self.state.dataset_status
        df = self.state.df

        if status is DatasetStatus.READY and df is not None:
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
            message = (
                "Dataset gagal dimuat. Periksa pesan error di halaman Dataset."
            )
        else:
            message = (
                "Dataset belum tersedia. Impor dataset melalui halaman Dataset."
            )
        self.status_label.setText(message)
        self.status_label.setToolTip("")
        self.status_label.setVisible(True)

    def _compute_overview(self, df: pd.DataFrame) -> None:
        self._computing_df = df
        self._failed_df = None
        self.progress_bar.setVisible(True)
        self.status_label.setText("Menghitung overview...")
        self.status_label.setToolTip("")
        self.status_label.setVisible(True)
        self._set_content_visible(False)

        worker = AnalysisWorker(build_overview, df)
        self._runner.start(
            worker,
            on_finished=lambda result, current=df: self._on_overview_ready(
                current,
                result,
            ),
            on_error=lambda message, current=df: self._on_overview_error(
                current,
                message,
            ),
            on_warning=lambda message, current=df: (
                self._on_overview_warning(current, message)
            ),
        )

    def _on_overview_ready(
        self,
        df: pd.DataFrame,
        result: object,
    ) -> None:
        if self._computing_df is not df:
            return
        if not isinstance(result, OverviewStats):
            self._on_overview_error(df, "Hasil overview tidak valid.")
            return

        self._computing_df = None
        self._failed_df = None
        self.state.set_overview(result)

    def _on_overview_error(
        self,
        df: pd.DataFrame,
        message: str,
    ) -> None:
        if self._computing_df is not df:
            return

        self._computing_df = None
        self._failed_df = df
        self._clear_display()
        lines = message.strip().splitlines()
        last_line = lines[-1] if lines else "Terjadi kesalahan."
        self.status_label.setText(
            f"Gagal menghitung overview: {last_line}"
        )
        self.status_label.setToolTip(message)
        self.status_label.setVisible(True)

    def _on_overview_warning(
        self,
        df: pd.DataFrame,
        message: str,
    ) -> None:
        if self._computing_df is not df:
            return
        self.status_label.setText(f"Peringatan overview: {message}")
        self.status_label.setToolTip(message)
        self.status_label.setVisible(True)

    def _render_overview(self) -> None:
        overview = self.state.overview
        if overview is None:
            return

        self._computing_df = None
        self._failed_df = None
        self.cases_value.setText(f"{overview.n_cases:,}")
        self.events_value.setText(f"{overview.n_events:,}")
        self.mean_value.setText(self._format_days(overview.mean_cycle_days))
        self.start_value.setText(self._format_timestamp(overview.start_time))
        self.end_value.setText(self._format_timestamp(overview.end_time))

        activity_frame = (
            overview.activity_counts.rename_axis("activity")
            .reset_index(name="count")
        )
        self.activity_model.set_dataframe(activity_frame)
        self.duration_model.set_dataframe(overview.case_durations)

        self._set_content_visible(True)
        self.progress_bar.setVisible(False)
        self.status_label.setText("")
        self.status_label.setToolTip("")

    def _clear_display(self) -> None:
        self.cases_value.setText("-")
        self.events_value.setText("-")
        self.mean_value.setText("-")
        self.start_value.setText("-")
        self.end_value.setText("-")
        self.activity_model.set_dataframe(
            pd.DataFrame(columns=["activity", "count"])
        )
        self.duration_model.set_dataframe(
            pd.DataFrame(columns=["case_id", "duration_days"])
        )
        self._set_content_visible(False)
        self.progress_bar.setVisible(False)

    def _set_content_visible(self, visible: bool) -> None:
        self.summary_group.setVisible(visible)
        self.tables_tabs.setVisible(visible)

    @staticmethod
    def _format_days(value: float | None) -> str:
        if value is None or pd.isna(value):
            return "-"
        return f"{value:,.2f} hari"

    @staticmethod
    def _format_timestamp(value: pd.Timestamp | None) -> str:
        if value is None or pd.isna(value):
            return "-"
        return f"{pd.Timestamp(value).strftime('%Y-%m-%d %H:%M:%S')} UTC"
