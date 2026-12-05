from __future__ import annotations

from collections.abc import Callable
from typing import Any

import pandas as pd
from PySide6.QtWidgets import QVBoxLayout, QWidget

from bpic17.analysis.bpic17_case_study import ACT_O_ACCEPTED, ACT_O_CANCELLED
from bpic17.analysis.ex_11_22 import run_11_22_for_activities
from bpic17.gui.state import AppState, DatasetStatus
from bpic17.gui.widgets.exercise_shell import ExerciseShell
from bpic17.gui.widgets.result_panel import ResultPanel
from bpic17.gui.workers import AnalysisWorker, WorkerRunner
from bpic17.models import AnalysisResult


class Ex1122Panel(QWidget):
    """Panel for Exercise 11.22 analysis."""

    EXERCISE_CODE = "11.22"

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
        self._analysis_fn = analysis_fn if analysis_fn is not None else run_11_22_for_activities
        self._uses_activity_parameters = analysis_fn is None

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
        self.shell = ExerciseShell(
            "Exercise 11.22",
            "Pasangan aktivitas berurutan di dalam satu case.",
            "Cari aktivitas lanjutan yang terjadi setelah aktivitas awal dalam case yang sama. "
            "Event lain dapat muncul di antara keduanya.",
            "Urutan event dievaluasi pada log aktif.",
            activities=(
                ("before", "Aktivitas awal", ACT_O_CANCELLED),
                ("after", "Aktivitas lanjutan", ACT_O_ACCEPTED),
            ),
            parent=self,
        )
        self.run_button = self.shell.run_button
        self.status_label = self.shell.status_label
        self.progress_bar = self.shell.progress_bar
        self.run_button.clicked.connect(self.run_analysis)
        self.shell.activities_changed.connect(self._on_activities_changed)

        self.result_panel = ResultPanel(parent=self)
        self.result_panel.setObjectName("result1122Panel")
        self.shell.add_result(self.result_panel, 1)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.shell)

    def run_analysis(self) -> None:
        if not self.state.has_dataset or self.state.df is None:
            self.shell.set_status("Dataset belum tersedia.")
            return

        df = self.state.df
        self._analysis_generation += 1
        current_gen = self._analysis_generation
        self._analyzing_df = df
        self._last_error = ""

        self._set_running_state(True)
        self.shell.set_status("Menjalankan analisis 11.22...")
        self.status_label.setToolTip("")

        parameters = self.shell.selected_activities() if self._uses_activity_parameters else {}
        worker = AnalysisWorker(self._analysis_fn, df, **parameters)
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
        self.shell.set_running(running, self.state.has_dataset)

    def _on_worker_finished(
        self, generation: int, target_df: pd.DataFrame, result: Any
    ) -> None:
        if generation != self._analysis_generation or self.state.df is not target_df:
            return
        self._set_running_state(False)
        if not isinstance(result, AnalysisResult):
            self._on_worker_error(
                generation, target_df, "Format hasil 11.22 tidak valid."
            )
            return
        self.shell.set_status("Analisis 11.22 selesai.", "success")
        self.state.set_results(self.EXERCISE_CODE, result)
        self.result_panel.set_result(result)

    def _on_worker_error(
        self, generation: int, target_df: pd.DataFrame, error_msg: str
    ) -> None:
        if generation != self._analysis_generation or self.state.df is not target_df:
            return
        self._set_running_state(False)
        self._last_error = error_msg
        first_line = (
            error_msg.strip().splitlines()[-1]
            if error_msg
            else "Terjadi kesalahan."
        )
        self.shell.set_status(f"Analisis gagal: {first_line}", "danger")
        self.status_label.setToolTip(error_msg)

    def _on_activities_changed(self) -> None:
        if self.state.results_for(self.EXERCISE_CODE):
            self.state.set_results(self.EXERCISE_CODE, [])
        self.result_panel.clear()
        self.shell.set_status("Pilihan aktivitas berubah. Jalankan analisis untuk memperbarui hasil.")

    def _on_dataset_changed(self) -> None:
        self.shell.set_activity_log(self.state.raw_df)
        self._analysis_generation += 1
        self._analyzing_df = None
        self._last_error = ""
        self._set_running_state(False)

        if self.state.has_dataset and self.state.df is not None:
            cached = self.state.results_for(self.EXERCISE_CODE)
            if cached:
                self.result_panel.set_result(cached[0])
                self.shell.set_status(
                    "Analisis siap (hasil tersimpan).", "success"
                )
            else:
                self.result_panel.clear()
                self.shell.set_status("Dataset siap. Klik 'Jalankan Analisis'.")
            self.run_button.setEnabled(True)
        else:
            self.result_panel.clear()
            if self.state.dataset_status is DatasetStatus.LOADING:
                self.shell.set_status("Memuat dataset...")
            elif self.state.dataset_status is DatasetStatus.ERROR:
                self.shell.set_status("Dataset gagal dimuat.", "danger")
            else:
                self.shell.set_status("Belum ada dataset yang dimuat.")
            self.run_button.setEnabled(False)
