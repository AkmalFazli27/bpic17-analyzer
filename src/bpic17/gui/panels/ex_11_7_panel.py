from __future__ import annotations

from collections.abc import Callable
from typing import Any

import pandas as pd
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from bpic17.analysis.ex_11_7 import run_11_7
from bpic17.gui.state import AppState, DatasetStatus
from bpic17.gui.widgets.result_panel import ResultPanel
from bpic17.gui.workers import AnalysisWorker, WorkerRunner
from bpic17.models import AnalysisResult

TAB_SPECS: tuple[tuple[str, str], ...] = (
    ("11.7-A", "11.7-A (Total Case)"),
    ("11.7-B", "11.7-B (Cycle Time)"),
    ("11.7-C", "11.7-C (Accepted)"),
    ("11.7-D", "11.7-D (Refused)"),
    ("11.7-E", "11.7-E (Cancelled)"),
)


class Ex117Panel(QWidget):
    """Panel for Exercise 11.7 A-E analysis."""

    EXERCISE_CODE = "11.7"

    def __init__(
        self,
        state: AppState | None = None,
        runner: WorkerRunner | None = None,
        parent: QWidget | None = None,
        analysis_fn: Callable[[pd.DataFrame], list[AnalysisResult]] | None = None,
    ) -> None:
        super().__init__(parent)
        self.state = state if state is not None else AppState(self)
        self._runner = runner if runner is not None else WorkerRunner(self)
        self._analysis_fn = analysis_fn if analysis_fn is not None else run_11_7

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

        title = QLabel("Exercise 11.7: Analisis Filter dan Cycle Time (A-E)", self)
        title_font = title.font()
        title_font.setPointSize(title_font.pointSize() + 3)
        title_font.setBold(True)
        title.setFont(title_font)
        layout.addWidget(title)

        description = QLabel(
            "Analisis komprehensif 11.7 A-E: total case, rata-rata cycle time, "
            "case dengan O_Accepted, case dengan O_Refused, dan case berakhir O_Cancelled.",
            self,
        )
        description.setWordWrap(True)
        layout.addWidget(description)

        control_layout = QHBoxLayout()
        self.run_button = QPushButton("Jalankan Analisis", self)
        self.run_button.setObjectName("run117Button")
        self.run_button.clicked.connect(self.run_analysis)
        control_layout.addWidget(self.run_button)

        self.status_label = QLabel("Belum ada dataset yang dimuat.", self)
        self.status_label.setObjectName("status117Label")
        self.status_label.setWordWrap(True)
        control_layout.addWidget(self.status_label, 1)

        layout.addLayout(control_layout)

        self.progress_bar = QProgressBar(self)
        self.progress_bar.setObjectName("progress117")
        self.progress_bar.setRange(0, 0)
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)

        self.tabs = QTabWidget(self)
        self.tabs.setObjectName("tabs117")
        self.result_panels: dict[str, ResultPanel] = {}

        for code, label in TAB_SPECS:
            panel = ResultPanel(parent=self.tabs)
            clean_code = code.replace("-", "_")
            panel.setObjectName(f"resultPanel_{clean_code}")
            self.tabs.addTab(panel, label)
            self.result_panels[code] = panel

        layout.addWidget(self.tabs, 1)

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
        self.status_label.setText("Menjalankan analisis 11.7 A-E...")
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

    def _on_worker_finished(
        self,
        generation: int,
        target_df: pd.DataFrame,
        result: Any,
    ) -> None:
        if generation != self._analysis_generation or self.state.df is not target_df:
            # Outdated result from an abandoned run or changed dataset
            return

        self._set_running_state(False)
        if not isinstance(result, list):
            self._on_worker_error(generation, target_df, "Format hasil 11.7 bukan list.")
            return

        self.status_label.setText("Analisis 11.7 selesai.")
        self.state.set_results(self.EXERCISE_CODE, result)
        self._render_results(result)

    def _on_worker_error(
        self,
        generation: int,
        target_df: pd.DataFrame,
        error_msg: str,
    ) -> None:
        if generation != self._analysis_generation or self.state.df is not target_df:
            return

        self._set_running_state(False)
        self._last_error = error_msg
        first_line = error_msg.strip().splitlines()[-1] if error_msg else "Terjadi kesalahan."
        self.status_label.setText(f"Analisis gagal: {first_line}")
        self.status_label.setToolTip(error_msg)

    def _render_results(self, results: list[AnalysisResult]) -> None:
        # Match by code, or by position if code doesn't match
        by_code = {r.code: r for r in results}
        for code, panel in self.result_panels.items():
            if code in by_code:
                panel.set_result(by_code[code])
            else:
                panel.clear()

        # If codes did not match, fallback to indexing
        if not any(code in by_code for code in self.result_panels) and results:
            for idx, panel in enumerate(self.result_panels.values()):
                if idx < len(results):
                    panel.set_result(results[idx])
                else:
                    panel.clear()

    def _clear_results(self) -> None:
        for panel in self.result_panels.values():
            panel.clear()

    def _on_dataset_changed(self) -> None:
        # Invalidate any running workers from previous dataset
        self._analysis_generation += 1
        self._analyzing_df = None
        self._last_error = ""
        self._set_running_state(False)

        if self.state.has_dataset and self.state.df is not None:
            cached = self.state.results_for(self.EXERCISE_CODE)
            if cached:
                self._render_results(cached)
                self.status_label.setText("Analisis siap (hasil tersimpan).")
            else:
                self._clear_results()
                self.status_label.setText("Dataset siap. Klik 'Jalankan Analisis'.")
            self.run_button.setEnabled(True)
        else:
            self._clear_results()
            if self.state.dataset_status is DatasetStatus.LOADING:
                self.status_label.setText("Memuat dataset...")
            elif self.state.dataset_status is DatasetStatus.ERROR:
                self.status_label.setText("Dataset gagal dimuat.")
            else:
                self.status_label.setText("Belum ada dataset yang dimuat.")
            self.run_button.setEnabled(False)
