from __future__ import annotations

from pathlib import Path

import pandas as pd
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from bpic17.gui import dataset_io
from bpic17.gui.state import AppState, DatasetStatus
from bpic17.gui.workers import AnalysisWorker, WorkerRunner
from bpic17.models import LogInfo


def _make_stat_card(label: str, value_text: str = "-", parent: QWidget | None = None) -> tuple[QWidget, QLabel]:
    """Create a small KPI stat card. Returns (card_widget, value_label)."""
    card = QWidget(parent)
    card.setStyleSheet(
        "QWidget { background: #FFFFFF; border: 1px solid #E2E8F0;"
        " border-radius: 8px; }"
    )
    layout = QVBoxLayout(card)
    layout.setContentsMargins(14, 10, 14, 10)
    layout.setSpacing(3)

    lbl = QLabel(label, card)
    lbl.setStyleSheet("font-size: 8.5pt; color: #64748B; font-weight: 500; border: none;")
    layout.addWidget(lbl)

    val = QLabel(value_text, card)
    val.setStyleSheet("font-size: 13pt; font-weight: 700; color: #172033; border: none;")
    layout.addWidget(val)

    return card, val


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
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 18, 24, 18)
        layout.setSpacing(12)

        # Header
        title = QLabel("Dataset Ingestion & Management", self)
        title.setStyleSheet("font-size: 14pt; font-weight: 700; color: #172033;")
        layout.addWidget(title)

        desc = QLabel(
            "Impor dan kelola event log BPI Challenge 2017 (.xes atau .xes.gz) untuk seluruh analisis proses mining.",
            self,
        )
        desc.setWordWrap(True)
        desc.setStyleSheet("font-size: 9.5pt; color: #64748B;")
        layout.addWidget(desc)

        # Action bar & Import Trigger Box
        self.import_card = QWidget(self)
        self.import_card.setObjectName("datasetImportCard")
        self.import_card.setStyleSheet(
            "QWidget#datasetImportCard { background-color: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 8px; }"
        )
        import_layout = QHBoxLayout(self.import_card)
        import_layout.setContentsMargins(16, 12, 16, 12)
        import_layout.setSpacing(16)

        info_box = QVBoxLayout()
        info_box.setSpacing(3)
        import_heading = QLabel("Event Log Ingestion", self.import_card)
        import_heading.setStyleSheet("font-size: 10pt; font-weight: 600; color: #172033; border: none;")
        info_box.addWidget(import_heading)

        import_sub = QLabel(
            "Format yang didukung: IEEE XES Standard (.xes) dan Compressed XES (.xes.gz)",
            self.import_card,
        )
        import_sub.setStyleSheet("font-size: 9pt; color: #64748B; border: none;")
        info_box.addWidget(import_sub)
        import_layout.addLayout(info_box, 1)

        self.import_button = QPushButton("Import Dataset...", self.import_card)
        self.import_button.setObjectName("importButton")
        self.import_button.setFixedHeight(34)
        self.import_button.setMinimumWidth(140)
        self.import_button.setStyleSheet(
            "QPushButton#importButton { background-color: #2563EB; color: #FFFFFF; "
            "border: none; border-radius: 6px; font-weight: 600; font-size: 9.5pt; padding: 7px 18px; }"
            "QPushButton#importButton:hover { background-color: #1D4ED8; }"
            "QPushButton#importButton:pressed { background-color: #1E40AF; }"
            "QPushButton#importButton:disabled { background-color: #F1F5F9; color: #94A3B8; border: 1px solid #E2E8F0; }"
        )
        self.import_button.clicked.connect(self.open_file_dialog)
        import_layout.addWidget(self.import_button)

        layout.addWidget(self.import_card)

        # Progress bar
        self.progress_bar = QProgressBar(self)
        self.progress_bar.setObjectName("importProgress")
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setVisible(False)
        self.progress_bar.setFixedHeight(5)
        layout.addWidget(self.progress_bar)

        # KPI cards row (4 cards: File, Cases, Events, Attributes)
        cards_row = QHBoxLayout()
        cards_row.setSpacing(10)

        self._file_card, self.file_value = _make_stat_card("Nama File Log", "-", self)
        self.file_value.setObjectName("datasetFileValue")
        self.file_value.setStyleSheet("font-size: 10pt; font-weight: 600; color: #172033; border: none;")
        self.file_value.setWordWrap(True)

        self._cases_card, self.cases_value = _make_stat_card("Total Cases", "0", self)
        self.cases_value.setObjectName("datasetCasesValue")

        self._events_card, self.events_value = _make_stat_card("Total Events", "0", self)
        self.events_value.setObjectName("datasetEventsValue")

        self._attrs_card, self.attributes_value = _make_stat_card("Jumlah Atribut", "0", self)
        self.attributes_value.setObjectName("datasetAttributesValue")

        cards_row.addWidget(self._file_card, 2)
        cards_row.addWidget(self._cases_card, 1)
        cards_row.addWidget(self._events_card, 1)
        cards_row.addWidget(self._attrs_card, 1)
        layout.addLayout(cards_row)

        # Empty State Box (visible when no dataset)
        self.empty_state_box = QWidget(self)
        self.empty_state_box.setObjectName("datasetEmptyStateBox")
        self.empty_state_box.setStyleSheet(
            "QWidget#datasetEmptyStateBox { background-color: #F8FAFC; border: 1.5px dashed #CBD5E1; border-radius: 8px; }"
        )
        empty_layout = QVBoxLayout(self.empty_state_box)
        empty_layout.setContentsMargins(24, 24, 24, 24)
        empty_layout.setSpacing(6)
        empty_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        empty_icon = QLabel("📁", self.empty_state_box)
        empty_icon.setStyleSheet("font-size: 24pt; border: none;")
        empty_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_layout.addWidget(empty_icon)

        empty_title = QLabel("Belum Ada Dataset yang Dimuat", self.empty_state_box)
        empty_title.setStyleSheet("font-size: 11pt; font-weight: 600; color: #334155; border: none;")
        empty_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_layout.addWidget(empty_title)

        empty_desc = QLabel(
            "Silakan klik tombol 'Import Dataset...' di atas untuk memilih file event log (.xes / .xes.gz).\n"
            "File 'datasets/BPI Challenge 2017.xes.gz' dapat ditemukan pada folder proyek.",
            self.empty_state_box,
        )
        empty_desc.setStyleSheet("font-size: 9pt; color: #64748B; border: none;")
        empty_desc.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_layout.addWidget(empty_desc)
        layout.addWidget(self.empty_state_box)

        # Status info group (visible when dataset loaded or error)
        self.info_group = QGroupBox("Status & Metadata Dataset", self)
        form = QFormLayout(self.info_group)
        form.setContentsMargins(14, 10, 14, 10)
        form.setSpacing(8)

        self.status_value = QLabel("Belum ada dataset yang dimuat.", self.info_group)
        self.status_value.setObjectName("datasetStatusValue")
        self.status_value.setWordWrap(True)
        form.addRow("Status:", self.status_value)

        self.attributes_list_label = QLabel("-", self.info_group)
        self.attributes_list_label.setWordWrap(True)
        self.attributes_list_label.setStyleSheet("font-size: 9pt; color: #475569;")
        form.addRow("Atribut Terdeteksi:", self.attributes_list_label)

        layout.addWidget(self.info_group)

        # Message view (warnings / logs)
        self.message_view = QPlainTextEdit(self)
        self.message_view.setObjectName("datasetMessageView")
        self.message_view.setReadOnly(True)
        self.message_view.setMaximumHeight(90)
        self.message_view.setVisible(False)
        layout.addWidget(self.message_view)

        layout.addStretch(1)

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

        source = str(path)
        self._last_warnings = []
        self._last_error = ""
        self._clear_messages()
        self.progress_bar.setValue(0)

        self.state.clear_dataset()
        self.state.set_dataset_status(
            DatasetStatus.LOADING,
            f"Memuat {Path(source).name}...",
        )

        self._import_generation += 1
        generation = self._import_generation
        worker = AnalysisWorker(dataset_io.load_dataset_file, source)
        self._runner.start(
            worker,
            on_finished=lambda result, current=generation: self._on_loaded(current, result),
            on_error=lambda message, current=generation: self._on_error(current, message),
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

    def _on_error(self, generation: int, message: str) -> None:
        if not self._is_current(generation):
            return
        self._last_error = message
        lines = message.strip().splitlines()
        last_line = lines[-1] if lines else "Terjadi kesalahan."
        self._append_message(f"Error:\n{message}")
        self.state.clear_dataset()
        self.state.set_dataset_status(
            DatasetStatus.ERROR,
            f"Gagal memuat dataset: {last_line}",
        )
        self.progress_bar.setVisible(False)

    def _on_loaded(self, generation: int, result: object) -> None:
        if not self._is_current(generation):
            return
        if not isinstance(result, tuple) or len(result) != 2:
            self._on_error(generation, "Hasil import dataset tidak valid.")
            return

        df, info = result
        if not isinstance(df, pd.DataFrame) or not isinstance(info, LogInfo):
            self._on_error(generation, "Hasil import dataset tidak valid.")
            return

        self.progress_bar.setValue(100)
        self.state.set_dataset(
            df,
            info,
            message=f"Dataset dimuat: {info.file_name}",
        )

    def _refresh_from_state(self) -> None:
        info = self.state.log_info
        has_info = info is not None
        self.file_value.setText(info.file_name if has_info else "-")
        self.cases_value.setText(f"{info.n_cases:,}" if has_info else "0")
        self.events_value.setText(f"{info.n_events:,}" if has_info else "0")

        n_attrs = len(info.attributes) if has_info and info.attributes else 0
        self.attributes_value.setText(f"{n_attrs:,}" if has_info else "0")
        if has_info and info.attributes:
            sample_attrs = ", ".join(info.attributes[:8])
            if len(info.attributes) > 8:
                sample_attrs += f", ... (+{len(info.attributes) - 8} lainnya)"
            self.attributes_list_label.setText(sample_attrs)
        else:
            self.attributes_list_label.setText("-")

        self.status_value.setText(self.state.dataset_message)
        self.status_value.setToolTip(self.state.dataset_message)

        # Toggle empty state vs info group
        self.empty_state_box.setVisible(not has_info)
        self.info_group.setVisible(has_info)

        loading = self.state.dataset_status is DatasetStatus.LOADING
        self.progress_bar.setVisible(loading)
        self.import_button.setEnabled(not loading)
        if loading and self.progress_bar.value() == 100:
            self.progress_bar.setValue(0)

    def _clear_messages(self) -> None:
        self.message_view.clear()
        self.message_view.setVisible(False)

    def _append_message(self, message: str) -> None:
        self.message_view.appendPlainText(message)
        self.message_view.setVisible(True)
