from __future__ import annotations

from collections.abc import Callable
from typing import Any

import pandas as pd
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from bpic17.analysis.ex_11_18 import run_11_18
from bpic17.gui.state import AppState, DatasetStatus
from bpic17.gui.widgets.result_panel import ResultPanel
from bpic17.gui.workers import AnalysisWorker, WorkerRunner
from bpic17.models import AnalysisResult


class Ex1118Panel(QWidget):
    """Panel for Exercise 11.18 analysis."""

    EXERCISE_CODE = "11.18"

    def __init__(
        self,
        state: AppState | None = None,
        runner: WorkerRunner | None = None,
        parent: QWidget | None = None,
        analysis_fn: Callable[[pd.DataFrame], AnalysisResult] | None = None,
    ) -> None:
        super().__init__(parent)
        self.state = state if state is not None else AppState(self)
        self._runner = runner if runner is not None else WorkerRunner(self)
        self._analysis_fn = analysis_fn if analysis_fn is not None else run_11_18

        self._analysis_generation = 0
        self._is_running = False
        self._analyzing_df: pd.DataFrame | None = None
        self._last_error = ""

        self._build_ui()
        self.state.dataset_changed.connect(self._on_dataset_changed)
        self._on_dataset_changed()

    @property
    def runner(self) -> WorkerRunner:
        return self._runner

    @property
    def is_running(self) -> bool:
        return self._is_running

    @property
    def last_error(self) -> str:
        return self._last_error

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 18, 24, 18)
        layout.setSpacing(10)

        # Header
        title = QLabel(
            "Exercise 11.18: Minimal Dua Complete oleh Resource yang Sama",
            self,
        )
        title.setStyleSheet("font-size: 14pt; font-weight: 700; color: #172033;")
        layout.addWidget(title)

        desc = QLabel(
            "Mencari case dengan minimal dua kemunculan complete "
            "W_Assess Potential Fraud yang ditangani oleh resource yang sama. "
            "Resource kosong/whitespace tidak dianggap sebagai resource.",
            self,
        )
        desc.setWordWrap(True)
        desc.setStyleSheet("font-size: 9.5pt; color: #64748B;")
        layout.addWidget(desc)

        # Action bar
        action_row = QHBoxLayout()
        action_row.setSpacing(12)

        self.run_button = QPushButton("Jalankan Analisis", self)
        self.run_button.setObjectName("run1118Button")
        self.run_button.setFixedHeight(34)
        self.run_button.clicked.connect(self.run_analysis)
        action_row.addWidget(self.run_button)

        self.status_label = QLabel("Belum ada dataset yang dimuat.", self)
        self.status_label.setObjectName("status1118Label")
        self.status_label.setWordWrap(True)
        self.status_label.setStyleSheet("font-size: 9.5pt; color: #64748B;")
        action_row.addWidget(self.status_label, 1)

        layout.addLayout(action_row)

        self.progress_bar = QProgressBar(self)
        self.progress_bar.setObjectName("progress1118")
        self.progress_bar.setRange(0, 0)
        self.progress_bar.setVisible(False)
        self.progress_bar.setFixedHeight(5)
        layout.addWidget(self.progress_bar)

        self.result_panel = ResultPanel(parent=self)
        self.result_panel.setObjectName("result1118Panel")
        layout.addWidget(self.result_panel, 1)

    def run_analysis(self) -> None:
        if not self.state.has_dataset or self.state.df is None:
            self.status_label.setText("Dataset belum tersedia.")
            return

        df = self.state.df
        self._analysis_generation += 1
        current_gen = self._analysis_generation
        self._analyzing_df = df
        self._last_error = ""

        self._set_running_state(True)
        self.status_label.setText("Menjalankan analisis 11.18...")
        self.status_label.setToolTip("")

        worker = AnalysisWorker(self._analysis_fn, df)
        self._runner.start(
            worker,
            on_finished=lambda res, gen=current_gen, target_df=df: (
                self._on_worker_finished(gen, target_df, res)
            ),
            on_error=lambda err, gen=current_gen, target_df=df: (
                self._on_worker_error(gen, target_df, err)
            ),
        )

    def _set_running_state(self, running: bool) -> None:
        self._is_running = running
        self.run_button.setEnabled(not running and self.state.has_dataset)
        self.progress_bar.setVisible(running)

    def _on_worker_finished(self, generation: int, target_df: pd.DataFrame, result: Any) -> None:
        if generation != self._analysis_generation or self.state.df is not target_df:
            return
        self._set_running_state(False)
        if not isinstance(result, AnalysisResult):
            self._on_worker_error(generation, target_df, "Format hasil 11.18 tidak valid.")
            return
        self.status_label.setText("Analisis 11.18 selesai.")
        self.state.set_results(self.EXERCISE_CODE, result)
        self.result_panel.set_result(result)

    def _on_worker_error(self, generation: int, target_df: pd.DataFrame, error_msg: str) -> None:
        if generation != self._analysis_generation or self.state.df is not target_df:
            return
        self._set_running_state(False)
        self._last_error = error_msg
        first_line = error_msg.strip().splitlines()[-1] if error_msg else "Terjadi kesalahan."
        self.status_label.setText(f"Analisis gagal: {first_line}")
        self.status_label.setToolTip(error_msg)

    def _on_dataset_changed(self) -> None:
        self._analysis_generation += 1
        self._analyzing_df = None
        self._last_error = ""
        self._set_running_state(False)

        if self.state.has_dataset and self.state.df is not None:
            cached = self.state.results_for(self.EXERCISE_CODE)
            if cached:
                self.result_panel.set_result(cached[0])
                self.status_label.setText("Analisis siap (hasil tersimpan).")
            else:
                self.result_panel.clear()
                self.status_label.setText("Dataset siap. Klik 'Jalankan Analisis'.")
            self.run_button.setEnabled(True)
        else:
            self.result_panel.clear()
            if self.state.dataset_status is DatasetStatus.LOADING:
                self.status_label.setText("Memuat dataset...")
            elif self.state.dataset_status is DatasetStatus.ERROR:
                self.status_label.setText("Dataset gagal dimuat.")
            else:
                self.status_label.setText("Belum ada dataset yang dimuat.")
            self.run_button.setEnabled(False)
