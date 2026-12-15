from __future__ import annotations

from pathlib import Path

import pandas as pd
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QFileDialog,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from bpic17 import config
from bpic17.core.log_schema import ColumnMapping, ColumnMappingError
from bpic17.gui import dataset_io
from bpic17.gui.state import AppState, DatasetStatus
from bpic17.gui.widgets.column_mapping_dialog import ColumnMappingDialog
from bpic17.gui.widgets.dataframe_model import DataFrameTableModel
from bpic17.gui.widgets.table_utils import configure_table
from bpic17.gui.widgets.empty_state import EmptyState
from bpic17.gui.widgets.info_banner import InfoBanner
from bpic17.gui.widgets.page_header import PageHeader
from bpic17.gui.widgets.scroll_page import use_scroll_page
from bpic17.gui.widgets.section_card import SectionCard
from bpic17.gui.widgets.stat_card import StatCard
from bpic17.gui.workers import AnalysisWorker, WorkerRunner
from bpic17.models import LogInfo


class DatasetPanel(QWidget):
    def __init__(
        self,
        state: AppState | None = None,
        runner: WorkerRunner | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.state = state if state is not None else AppState(self)
        self._runner = runner if runner is not None else WorkerRunner(self)
        self._last_warnings: list[str] = []
        self._last_error: str = ""
        self._import_generation = 0
        self._active_source: Path | None = None
        self._attributes_frame = pd.DataFrame(columns=["Atribut", "Tipe"])

        self._build_ui()
        self.state.dataset_changed.connect(self._refresh_from_state)
        self._refresh_from_state()

    @property
    def runner(self) -> WorkerRunner:
        return self._runner

    @property
    def last_warnings(self) -> list[str]:
        return list(self._last_warnings)

    @property
    def last_error(self) -> str:
        return self._last_error

    def _build_ui(self) -> None:
        layout = use_scroll_page(self, content_min_height=880)

        self.header = PageHeader(
            "Dataset",
            "Impor event log XES, periksa ringkasan di halaman ini, lalu buka Statistik, Case, Varian, atau Process Discovery.",
            self,
        )
        self.import_button = QPushButton("Impor Dataset...", self)
        self.import_button.setProperty("variant", "primary")
        self.import_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.import_button.setToolTip("Pilih file event log (.xes atau .xes.gz)")
        self.import_button.clicked.connect(self.open_file_dialog)
        self.header.add_action(self.import_button)
        layout.addWidget(self.header)

        layout.addWidget(self._build_steps())

        self.banner = InfoBanner("info", "", parent=self)
        layout.addWidget(self.banner)

        self.progress_bar = QProgressBar(self)
        self.progress_bar.setObjectName("importProgress")
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setVisible(False)
        self.progress_bar.setFixedHeight(6)
        layout.addWidget(self.progress_bar)

        cards_row = QGridLayout()
        cards_row.setContentsMargins(0, 0, 0, 0)
        cards_row.setHorizontalSpacing(10)
        cards_row.setVerticalSpacing(10)

        file_card = StatCard("Nama File", "-", icon="▤", parent=self)
        self.file_value = file_card.value_label
        self.file_value.setObjectName("datasetFileValue")
        self.file_value.setProperty("compact", True)
        self._file_card = file_card

        cases_card = StatCard("Total Case", "0", icon="◫", parent=self)
        self.cases_value = cases_card.value_label
        self.cases_value.setObjectName("datasetCasesValue")

        events_card = StatCard("Total Event", "0", icon="≡", parent=self)
        self.events_value = events_card.value_label
        self.events_value.setObjectName("datasetEventsValue")

        activities_card = StatCard("Aktivitas", "0", icon="◇", parent=self)
        self.activities_value = activities_card.value_label

        attributes_card = StatCard("Atribut", "0", icon="⌗", parent=self)
        self.attributes_value = attributes_card.value_label

        range_card = StatCard(
            "Rentang Waktu",
            "-",
            icon="◷",
            subtitle="Awal s/d akhir event",
            parent=self,
        )
        self._range_card = range_card
        self.time_range_value = range_card.value_label

        cards_row.addWidget(file_card, 0, 0)
        cards_row.addWidget(cases_card, 0, 1)
        cards_row.addWidget(events_card, 0, 2)
        cards_row.addWidget(activities_card, 1, 0)
        cards_row.addWidget(attributes_card, 1, 1)
        cards_row.addWidget(range_card, 1, 2)

        self.summary_group = QWidget(self)
        self.summary_group.setLayout(cards_row)
        layout.addWidget(self.summary_group)

        self.empty_state = EmptyState(
            icon="▤",
            title="Belum ada dataset",
            description=(
                "Mulai dengan memilih file event log XES. Setelah dimuat, "
                "ringkasan case, event, aktivitas, dan atribut akan tampil di sini."
            ),
            action_text="Impor Dataset",
            parent=self,
        )
        self.empty_state.action_clicked.connect(self.open_file_dialog)
        self.empty_state_box = self.empty_state
        layout.addWidget(self.empty_state)

        self.attributes_card = SectionCard(
            "Atribut Terdeteksi",
            "Cari atribut untuk memeriksa ketersediaan kolom pada log.",
            self,
        )
        search_row = QHBoxLayout()
        search_row.setContentsMargins(0, 0, 0, 0)
        search_row.setSpacing(8)
        self.attribute_search = QLineEdit(self.attributes_card)
        self.attribute_search.setPlaceholderText("Cari atribut...")
        self.attribute_search.setClearButtonEnabled(True)
        self.attribute_search.setToolTip("Ketik untuk menyaring daftar atribut")
        self.attribute_search.textChanged.connect(self._filter_attribute_table)
        search_row.addWidget(self.attribute_search, 1)
        self.attributes_card.add_layout(search_row)

        self.attributes_model = DataFrameTableModel(parent=self)
        self.attributes_table = QTableView(self.attributes_card)
        self.attributes_table.setObjectName("attributesTable")
        self.attributes_table.setModel(self.attributes_model)
        configure_table(self.attributes_table)
        self.attributes_table.setMinimumHeight(280)
        self.attributes_card.add_widget(self.attributes_table, 1)
        layout.addWidget(self.attributes_card, 1)

        self.info_group = SectionCard("Status & Metadata", "", self)
        self.status_value = QLabel("Belum ada dataset yang dimuat.", self.info_group)
        self.status_value.setObjectName("datasetStatusValue")
        self.status_value.setWordWrap(True)
        self.info_group.add_widget(self.status_value)

        self.mapping_value = QLabel("-", self.info_group)
        self.mapping_value.setObjectName("datasetMappingValue")
        self.mapping_value.setTextFormat(Qt.TextFormat.PlainText)
        self.mapping_value.setWordWrap(True)
        self.info_group.add_widget(self.mapping_value)

        self.mapping_button = QPushButton("Koreksi Pemetaan Kolom...", self.info_group)
        self.mapping_button.clicked.connect(self.edit_column_mapping)
        self.info_group.add_widget(self.mapping_button)

        self.attributes_list_label = QLabel("-", self.info_group)
        self.attributes_list_label.setObjectName("captionText")
        self.attributes_list_label.setWordWrap(True)
        self.attributes_list_label.setStyleSheet("")
        self.info_group.add_widget(self.attributes_list_label)
        layout.addWidget(self.info_group)

        self.message_view = QPlainTextEdit(self)
        self.message_view.setObjectName("datasetMessageView")
        self.message_view.setReadOnly(True)
        self.message_view.setMaximumHeight(90)
        self.message_view.setVisible(False)
        layout.addWidget(self.message_view)

    def _build_steps(self) -> QWidget:
        row = QWidget(self)
        steps = QHBoxLayout(row)
        steps.setContentsMargins(0, 0, 0, 0)
        steps.setSpacing(8)
        entries = (
            ("1", "Impor Dataset", "Klik 'Impor Dataset...' di kanan atas (.xes / .xes.gz)"),
            ("2", "Periksa Ringkasan", "6 kartu metrik & tabel atribut tampil di bawah"),
            ("3", "Mulai Analisis", "Buka menu Statistik, Case, Varian, atau Discovery"),
        )
        for number, title, detail in entries:
            step = QWidget(row)
            step_layout = QHBoxLayout(step)
            step_layout.setContentsMargins(10, 8, 10, 8)
            step_layout.setSpacing(8)
            badge = QLabel(number, step)
            badge.setObjectName("valueText")
            badge.setFixedWidth(18)
            badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
            badge.setToolTip(f"Langkah {number}: {title}")
            text_layout = QVBoxLayout()
            text_layout.setContentsMargins(0, 0, 0, 0)
            text_layout.setSpacing(0)
            title_lbl = QLabel(title, step)
            title_lbl.setObjectName("valueText")
            detail_lbl = QLabel(detail, step)
            detail_lbl.setObjectName("captionText")
            detail_lbl.setWordWrap(True)
            text_layout.addWidget(title_lbl)
            text_layout.addWidget(detail_lbl)
            step_layout.addWidget(badge)
            step_layout.addLayout(text_layout, 1)
            steps.addWidget(step, 1)
        return row

    def open_file_dialog(self) -> None:
        start_dir = Path.cwd()
        datasets_dir = start_dir / "datasets"
        if datasets_dir.is_dir():
            start_dir = datasets_dir

        path, _ = QFileDialog.getOpenFileName(
            self,
            "Pilih file XES",
            str(start_dir),
            "XES (*.xes *.xes.gz);;Semua file (*)",
        )
        if path:
            self.load_dataset(path)

    def load_dataset(self, path: str | Path) -> None:
        if self.state.dataset_status is DatasetStatus.LOADING:
            self._append_message("Import sedang berjalan.")
            return

        source = Path(path).absolute()
        self._import_generation += 1
        self._start_import(self._import_generation, source)

    def _start_import(
        self, generation: int, source: Path, mapping: ColumnMapping | None = None
    ) -> None:
        self._last_warnings = []
        self._last_error = ""
        self._clear_messages()
        self.banner.clear()
        self.progress_bar.setValue(0)

        self.state.set_dataset_status(
            DatasetStatus.LOADING,
            f"Memuat {source.name}...",
        )

        worker = AnalysisWorker(dataset_io.import_dataset, str(source), mapping)
        self._runner.start(
            worker,
            on_finished=lambda result: self._on_loaded(generation, source, result),
            on_error=lambda message: self._on_error(generation, source, message),
            on_progress=lambda value, current=generation: self._on_progress(current, value),
            on_warning=lambda message, current=generation: self._on_warning(current, message),
        )

    def _is_current(self, generation: int) -> bool:
        return generation == self._import_generation

    def _on_progress(self, generation: int, value: int) -> None:
        if not self._is_current(generation):
            return
        self.progress_bar.setValue(value)

    def _on_warning(self, generation: int, message: str) -> None:
        if not self._is_current(generation):
            return
        self._last_warnings.append(message)
        self._append_message(f"Peringatan: {message}")
        self.banner.set_level("warning")
        self.banner.set_message(f"Peringatan saat memuat: {message}")

    def _finish_unsuccessful(self, message: str, *, cancelled: bool = False) -> str:
        if self.state.log_info is not None:
            message += f" Dataset aktif tetap {self.state.log_info.file_name}."
            status = DatasetStatus.READY
        else:
            status = DatasetStatus.EMPTY if cancelled else DatasetStatus.ERROR
        self.state.set_dataset_status(status, message)
        return message

    def _on_error(self, generation: int, source: Path, message: str) -> None:
        if not self._is_current(generation):
            return
        self._last_error = message
        lines = message.strip().splitlines()
        reason = lines[-1].partition(": ")[2] if lines else ""
        summary = self._finish_unsuccessful(
            f"Gagal memuat {source.name}. {reason or 'Terjadi kesalahan saat mengimpor log.'}"
        )
        self.banner.set_level("danger")
        self.banner.set_message(summary, details=message)

    def _on_loaded(self, generation: int, source: Path, result: object) -> None:
        if not self._is_current(generation):
            return
        if isinstance(result, ColumnMappingError):
            self._show_mapping_dialog(generation, source, result.columns, result.mapping, str(result))
            return
        if not isinstance(result, tuple) or len(result) != 2:
            self._on_error(generation, source, "ValueError: Hasil impor dataset tidak valid.")
            return

        df, info = result
        if not isinstance(df, pd.DataFrame) or not isinstance(info, LogInfo):
            self._on_error(generation, source, "ValueError: Hasil impor dataset tidak valid.")
            return

        self._active_source = source
        self.progress_bar.setValue(100)
        self.state.set_dataset(
            df,
            info,
            message=f"Dataset dimuat: {info.file_name}",
        )
        self.banner.set_level("success")
        self.banner.set_message(
            f"Dataset {info.file_name} berhasil dimuat. Lanjut ke Overview."
        )

    def edit_column_mapping(self) -> None:
        df = self.state.raw_df
        info = self.state.log_info
        if (
            df is None or info is None or self._active_source is None
            or not self.mapping_button.isEnabled()
        ):
            return
        self._import_generation += 1
        self._show_mapping_dialog(
            self._import_generation,
            self._active_source,
            tuple(info.attributes),
            df.attrs["column_mapping"],
            "Pilih kolom sumber untuk setiap peran. Menerapkan perubahan akan mereset filter dan hasil analisis.",
        )

    def _show_mapping_dialog(
        self,
        generation: int,
        source: Path,
        columns: tuple[str, ...],
        mapping: ColumnMapping,
        message: str,
    ) -> None:
        dialog = ColumnMappingDialog(columns, mapping, message, self)
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        was_loading = self.state.dataset_status is DatasetStatus.LOADING
        self.progress_bar.hide()

        def finish(result: int) -> None:
            if not self._is_current(generation):
                return
            if result == QDialog.DialogCode.Accepted:
                if was_loading or dialog.mapping != mapping:
                    self._start_import(generation, source, dialog.mapping)
            elif was_loading:
                summary = self._finish_unsuccessful("Pemetaan kolom dibatalkan.", cancelled=True)
                self.banner.set_level("info")
                self.banner.set_message(summary)

        dialog.finished.connect(finish)
        dialog.open()

    def _refresh_from_state(self) -> None:
        info = self.state.log_info
        df = self.state.raw_df
        has_info = info is not None

        self.file_value.setText(info.file_name if has_info else "-")
        self.cases_value.setText(f"{info.n_cases:,}" if has_info else "0")
        self.events_value.setText(f"{info.n_events:,}" if has_info else "0")

        n_attrs = len(info.attributes) if has_info and info.attributes else 0
        self.attributes_value.setText(f"{n_attrs:,}" if has_info else "0")

        n_activities = 0
        time_range = "-"
        time_tooltip = ""
        if has_info and df is not None and not df.empty:
            if config.ACTIVITY in df.columns:
                n_activities = int(df[config.ACTIVITY].dropna().nunique())
            time_range, time_tooltip = self._format_time_range_with_tooltip(df)
        self.activities_value.setText(f"{n_activities:,}" if has_info else "0")
        self.time_range_value.setText(time_range)
        self.time_range_value.setToolTip(time_tooltip)
        self._range_card.setToolTip(time_tooltip)

        mapping = df.attrs.get("column_mapping", ColumnMapping()) if df is not None else None
        self.mapping_value.setText(
            f"Case ID · {mapping.case_id}\nAktivitas · {mapping.activity}\nTimestamp · {mapping.timestamp}"
            if mapping is not None
            else "-"
        )

        if has_info and info.attributes:
            sample_attrs = ", ".join(info.attributes[:8])
            if len(info.attributes) > 8:
                sample_attrs += f", ... (+{len(info.attributes) - 8} lainnya)"
            self.attributes_list_label.setText(sample_attrs)
        else:
            self.attributes_list_label.setText("-")

        self.status_value.setText(self.state.dataset_message)
        self.status_value.setToolTip(self.state.dataset_message)
        self._refresh_attribute_table(info, df)

        self.empty_state.setVisible(not has_info)
        self.summary_group.setVisible(has_info or self.state.dataset_status is DatasetStatus.LOADING)
        self.attributes_card.setVisible(has_info)
        self.info_group.setVisible(has_info)

        loading = self.state.dataset_status is DatasetStatus.LOADING
        self.progress_bar.setVisible(loading)
        self.import_button.setEnabled(not loading)
        self.mapping_button.setEnabled(
            not loading and self._active_source is not None and df is not None
            and "column_mapping" in df.attrs
        )
        if loading and self.progress_bar.value() == 100:
            self.progress_bar.setValue(0)

    def _format_time_range(self, df: pd.DataFrame) -> str:
        short, _full = self._format_time_range_with_tooltip(df)
        return short

    def _format_time_range_with_tooltip(self, df: pd.DataFrame) -> tuple[str, str]:
        if config.TIMESTAMP not in df.columns:
            return "-", ""
        timestamps = pd.to_datetime(
            df[config.TIMESTAMP], errors="coerce", utc=True, format="mixed"
        ).dropna()
        if timestamps.empty:
            return "-", ""
        t_min = timestamps.min()
        t_max = timestamps.max()
        short = (
            f"{t_min.day} {t_min.strftime('%b')} {t_min.year} \u2013 "
            f"{t_max.day} {t_max.strftime('%b')} {t_max.year}"
        )
        full = f"{t_min:%Y-%m-%d %H:%M:%S} \u2013 {t_max:%Y-%m-%d %H:%M:%S} (UTC)"
        return short, full

    def _refresh_attribute_table(
        self,
        info: LogInfo | None,
        df: pd.DataFrame | None,
    ) -> None:
        if info is None or not info.attributes:
            self._attributes_frame = pd.DataFrame(columns=["Atribut", "Tipe"])
        else:
            types: dict[str, str] = {}
            if df is not None:
                aliases = df.attrs.get("source_attribute_aliases", {})
                dtypes = df.dtypes
                types = {
                    column: str(dtypes.get(aliases.get(column, column), "-"))
                    for column in info.attributes
                }
            self._attributes_frame = pd.DataFrame(
                {
                    "Atribut": list(info.attributes),
                    "Tipe": [types.get(col, "-") for col in info.attributes],
                }
            )
        self._filter_attribute_table(self.attribute_search.text())

    def _filter_attribute_table(self, query: str) -> None:
        query = (query or "").strip().casefold()
        if self._attributes_frame.empty:
            self.attributes_model.set_dataframe(self._attributes_frame)
            return
        if not query:
            filtered = self._attributes_frame
        else:
            mask = self._attributes_frame["Atribut"].astype(str).str.casefold().str.contains(
                query, regex=False, na=False
            )
            filtered = self._attributes_frame.loc[mask].reset_index(drop=True)
        self.attributes_model.set_dataframe(filtered)

    def _clear_messages(self) -> None:
        self.message_view.clear()
        self.message_view.setVisible(False)

    def _append_message(self, message: str) -> None:
        self.message_view.appendPlainText(message)
        self.message_view.setVisible(True)
