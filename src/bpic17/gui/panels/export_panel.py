from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFileDialog,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from bpic17.export.exporter import export_cases, export_summary
from bpic17.gui.state import AppState
from bpic17.gui.workers import WorkerRunner
from bpic17.models import AnalysisResult

_FEEDBACK_DEFAULT = "font-size: 9.5pt; color: #64748B;"
_FEEDBACK_SUCCESS = "font-size: 9.5pt; color: #16A34A; font-weight: 600;"
_FEEDBACK_ERROR = "font-size: 9.5pt; color: #DC2626; font-weight: 600;"


class ExportPanel(QWidget):
    """Panel for exporting analysis results and cases to CSV."""

    def __init__(
        self,
        state: AppState | None = None,
        runner: WorkerRunner | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.state = state if state is not None else AppState(self)
        self._runner = runner if runner is not None else WorkerRunner(self)
        self._last_error = ""

        self._build_ui()
        self.state.dataset_changed.connect(self._on_results_changed)
        self.state.results_changed.connect(self._on_results_changed)
        self._on_results_changed()

    @property
    def runner(self) -> WorkerRunner:
        return self._runner

    @property
    def last_error(self) -> str:
        return self._last_error

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 18, 24, 18)
        layout.setSpacing(12)

        # Header
        title = QLabel("Export Data Analisis", self)
        title.setStyleSheet("font-size: 14pt; font-weight: 700; color: #172033;")
        layout.addWidget(title)

        desc = QLabel(
            "Ekspor ringkasan seluruh hasil latihan atau daftar case ID dan "
            "kolom bukti (evidence) ke format CSV (UTF-8 with BOM).",
            self,
        )
        desc.setWordWrap(True)
        desc.setStyleSheet("font-size: 9.5pt; color: #64748B;")
        layout.addWidget(desc)

        self.status_label = QLabel("Belum ada hasil analisis yang siap diekspor.", self)
        self.status_label.setObjectName("exportStatusLabel")
        self.status_label.setWordWrap(True)
        self.status_label.setStyleSheet("font-size: 9.5pt; color: #64748B;")
        layout.addWidget(self.status_label)

        # Section 1: Summary Export
        summary_group = QGroupBox("Ekspor Ringkasan Semua Analisis", self)
        summary_group.setObjectName("summaryExportGroup")
        sg_layout = QVBoxLayout(summary_group)
        sg_layout.setContentsMargins(14, 10, 14, 12)
        sg_layout.setSpacing(8)

        summary_desc = QLabel(
            "Format: CSV (UTF-8 BOM)\n"
            "Kolom: kode, judul, aturan, n_cases, denominator, persentase, "
            "mean_cycle_days, notes",
            summary_group,
        )
        summary_desc.setWordWrap(True)
        summary_desc.setStyleSheet("font-size: 9pt; color: #64748B;")
        sg_layout.addWidget(summary_desc)

        self.export_summary_button = QPushButton("Ekspor Ringkasan CSV...", summary_group)
        self.export_summary_button.setObjectName("exportSummaryButton")
        self.export_summary_button.setFixedHeight(34)
        self.export_summary_button.clicked.connect(self.export_summary_dialog)
        sg_layout.addWidget(self.export_summary_button)
        layout.addWidget(summary_group)

        # Section 2: Cases & Evidence Export
        cases_group = QGroupBox("Ekspor Kasus & Evidence per Latihan", self)
        cases_group.setObjectName("casesExportGroup")
        cg_layout = QVBoxLayout(cases_group)
        cg_layout.setContentsMargins(14, 10, 14, 12)
        cg_layout.setSpacing(8)

        combo_row = QHBoxLayout()
        combo_lbl = QLabel("Pilih Hasil Analisis:", cases_group)
        combo_lbl.setStyleSheet("font-size: 9.5pt; color: #64748B;")
        combo_row.addWidget(combo_lbl)
        self.exercise_combo = QComboBox(cases_group)
        self.exercise_combo.setObjectName("exportExerciseCombo")
        combo_row.addWidget(self.exercise_combo, 1)
        cg_layout.addLayout(combo_row)

        self.include_evidence_check = QCheckBox(
            "Sertakan kolom bukti (evidence)", cases_group
        )
        self.include_evidence_check.setObjectName("includeEvidenceCheck")
        self.include_evidence_check.setChecked(True)
        cg_layout.addWidget(self.include_evidence_check)

        self.export_cases_button = QPushButton("Ekspor Daftar Case CSV...", cases_group)
        self.export_cases_button.setObjectName("exportCasesButton")
        self.export_cases_button.setFixedHeight(34)
        self.export_cases_button.clicked.connect(self.export_cases_dialog)
        cg_layout.addWidget(self.export_cases_button)
        layout.addWidget(cases_group)

        # Feedback Area
        feedback_group = QGroupBox("Status Ekspor", self)
        feedback_group.setObjectName("feedbackGroup")
        fg_layout = QVBoxLayout(feedback_group)
        fg_layout.setContentsMargins(14, 10, 14, 10)
        self.feedback_label = QLabel("Belum ada aktivitas ekspor.", feedback_group)
        self.feedback_label.setObjectName("exportFeedbackLabel")
        self.feedback_label.setWordWrap(True)
        self.feedback_label.setStyleSheet(_FEEDBACK_DEFAULT)
        fg_layout.addWidget(self.feedback_label)
        layout.addWidget(feedback_group)

        layout.addStretch(1)

    def _on_results_changed(self) -> None:
        results = self.state.all_results()
        self.exercise_combo.clear()

        if not results:
            self.status_label.setText(
                "Belum ada hasil analisis yang siap diekspor. "
                "Jalankan latihan terlebih dahulu."
            )
            self.export_summary_button.setEnabled(False)
            self.export_cases_button.setEnabled(False)
            self.exercise_combo.setEnabled(False)
            return

        self.status_label.setText(
            f"Tersedia {len(results)} hasil analisis yang siap diekspor."
        )
        self.export_summary_button.setEnabled(True)
        self.export_cases_button.setEnabled(True)
        self.exercise_combo.setEnabled(True)

        for result in results:
            label = f"[{result.code}] {result.title} ({result.n_cases:,} case)"
            self.exercise_combo.addItem(label, userData=result)

    def current_selected_result(self) -> AnalysisResult | None:
        return self.exercise_combo.currentData()

    def export_summary_to_path(self, path: str | Path) -> bool:
        results = self.state.all_results()
        if not results:
            self._last_error = "Tidak ada hasil analisis untuk diekspor."
            self.feedback_label.setText(f"Gagal: {self._last_error}")
            self.feedback_label.setStyleSheet(_FEEDBACK_ERROR)
            return False
        try:
            export_summary(results, str(path))
            self._last_error = ""
            self.feedback_label.setText(
                f"Sukses: Ringkasan {len(results)} analisis berhasil disimpan ke {path}"
            )
            self.feedback_label.setStyleSheet(_FEEDBACK_SUCCESS)
            return True
        except Exception as exc:
            self._last_error = str(exc)
            self.feedback_label.setText(f"Gagal mengekspor ringkasan: {exc}")
            self.feedback_label.setStyleSheet(_FEEDBACK_ERROR)
            return False

    def export_cases_to_path(
        self,
        result: AnalysisResult,
        path: str | Path,
        include_evidence: bool = False,
    ) -> bool:
        try:
            export_cases(result, str(path), include_evidence=include_evidence)
            self._last_error = ""
            evidence_note = "dengan evidence" if include_evidence else "hanya ID"
            self.feedback_label.setText(
                f"Sukses: {result.n_cases} case [{result.code}] "
                f"({evidence_note}) berhasil disimpan ke {path}"
            )
            self.feedback_label.setStyleSheet(_FEEDBACK_SUCCESS)
            return True
        except Exception as exc:
            self._last_error = str(exc)
            self.feedback_label.setText(f"Gagal mengekspor case [{result.code}]: {exc}")
            self.feedback_label.setStyleSheet(_FEEDBACK_ERROR)
            return False

    def export_summary_dialog(self) -> str | None:
        if not self.state.all_results():
            return None
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Simpan Ringkasan Analisis",
            "bpic17_analysis_summary.csv",
            "CSV Files (*.csv);;All Files (*)",
        )
        if not file_path:
            return None
        if self.export_summary_to_path(file_path):
            return file_path
        return None

    def export_cases_dialog(self) -> str | None:
        result = self.current_selected_result()
        if result is None:
            return None
        clean_code = result.code.replace(".", "_").replace("-", "_")
        default_name = f"cases_{clean_code}.csv"
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            f"Simpan Kasus Analisis {result.code}",
            default_name,
            "CSV Files (*.csv);;All Files (*)",
        )
        if not file_path:
            return None
        include_evidence = self.include_evidence_check.isChecked()
        if self.export_cases_to_path(result, file_path, include_evidence=include_evidence):
            return file_path
        return None
