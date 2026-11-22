from __future__ import annotations

from pathlib import Path

import pandas as pd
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

        title = QLabel("Dataset", self)
        title_font = title.font()
        title_font.setPointSize(title_font.pointSize() + 4)
        title_font.setBold(True)
        title.setFont(title_font)
        layout.addWidget(title)

        description = QLabel(
            "Impor file event log BPIC17 berformat .xes atau .xes.gz.",
            self,
        )
        description.setWordWrap(True)
        layout.addWidget(description)

        controls = QHBoxLayout()
        self.import_button = QPushButton("Import Dataset", self)
        self.import_button.setObjectName("importButton")
        self.import_button.clicked.connect(self.open_file_dialog)
        controls.addWidget(self.import_button)
        controls.addStretch(1)
        layout.addLayout(controls)

        self.progress_bar = QProgressBar(self)
        self.progress_bar.setObjectName("importProgress")
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)

        info_group = QGroupBox("Informasi Dataset", self)
        form = QFormLayout(info_group)

        self.file_value = QLabel("-", info_group)
        self.file_value.setObjectName("datasetFileValue")
        self.file_value.setWordWrap(True)
        self.status_value = QLabel(
            "Belum ada dataset yang dimuat.",
            info_group,
        )
        self.status_value.setObjectName("datasetStatusValue")
        self.status_value.setWordWrap(True)
        self.cases_value = QLabel("0", info_group)
        self.cases_value.setObjectName("datasetCasesValue")
        self.events_value = QLabel("0", info_group)
        self.events_value.setObjectName("datasetEventsValue")

        form.addRow("Nama file:", self.file_value)
        form.addRow("Status:", self.status_value)
        form.addRow("Jumlah case:", self.cases_value)
        form.addRow("Jumlah event:", self.events_value)
        layout.addWidget(info_group)

        self.message_view = QPlainTextEdit(self)
        self.message_view.setObjectName("datasetMessageView")
        self.message_view.setReadOnly(True)
        self.message_view.setMaximumHeight(140)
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
            on_finished=lambda result, current=generation: self._on_loaded(
                current,
                result,
            ),
            on_error=lambda message, current=generation: self._on_error(
                current,
                message,
            ),
            on_progress=lambda value, current=generation: self._on_progress(
                current,
                value,
            ),
            on_warning=lambda message, current=generation: self._on_warning(
                current,
                message,
            ),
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
        self.file_value.setText(info.file_name if info is not None else "-")
        self.cases_value.setText(
            f"{info.n_cases:,}" if info is not None else "0"
        )
        self.events_value.setText(
            f"{info.n_events:,}" if info is not None else "0"
        )
        self.status_value.setText(self.state.dataset_message)
        self.status_value.setToolTip(self.state.dataset_message)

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
