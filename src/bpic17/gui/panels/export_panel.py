from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from bpic17.export.exporter import export_cases, export_summary
from bpic17.gui.state import AppState
from bpic17.gui.widgets.empty_state import EmptyState
from bpic17.gui.widgets.info_banner import InfoBanner
from bpic17.gui.widgets.page_header import PageHeader
from bpic17.gui.widgets.scroll_page import use_scroll_page
from bpic17.gui.widgets.section_card import SectionCard
from bpic17.gui.workers import WorkerRunner
from bpic17.models import AnalysisResult


class ExportPanel(QWidget):
    """Panel for exporting analysis results and cases to CSV."""

    exercise_requested = Signal()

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
        layout = use_scroll_page(self, content_min_height=620)

        self.header = PageHeader(
            "Export",
            "Ekspor ringkasan hasil analisis atau daftar case beserta evidence ke CSV.",
            self,
        )
        layout.addWidget(self.header)

        self.status_label = QLabel(
            "Belum ada hasil analisis yang siap diekspor.", self
        )
        self.status_label.setObjectName("mutedText")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)

        self.empty_state = EmptyState(
            icon="⇩",
            title="Belum ada hasil untuk diekspor",
            description=(
                "Jalankan salah satu latihan terlebih dahulu. Hasil analisis "
                "akan tersedia di halaman ini untuk diekspor ke CSV."
            ),
            action_text="Buka Exercise 11.7",
            parent=self,
        )
        self.empty_state.action_clicked.connect(self.exercise_requested)
        layout.addWidget(self.empty_state)

        self.content = QWidget(self)
        content_layout = QVBoxLayout(self.content)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(16)

        summary_card = SectionCard(
            "Ekspor Ringkasan Semua Analisis",
            "Satu baris per hasil analisis, siap dibuka di spreadsheet.",
            self.content,
        )
        summary_desc = QLabel(
            "Format CSV (UTF-8 BOM). Kolom: kode, judul, aturan, n_cases, "
            "denominator, persentase, mean_cycle_days, notes.",
            summary_card,
        )
        summary_desc.setObjectName("mutedText")
        summary_desc.setWordWrap(True)
        summary_card.add_widget(summary_desc)

        self.export_summary_button = QPushButton(
            "Ekspor Ringkasan CSV...", summary_card
        )
        self.export_summary_button.setProperty("variant", "primary")
        self.export_summary_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.export_summary_button.setToolTip("Simpan ringkasan semua analisis")
        self.export_summary_button.clicked.connect(self.export_summary_dialog)
        summary_card.add_widget(self.export_summary_button)
        content_layout.addWidget(summary_card)

        cases_card = SectionCard(
            "Ekspor Kasus & Evidence per Latihan",
            "Pilih satu hasil analisis, lalu tentukan apakah evidence disertakan.",
            self.content,
        )
        combo_row = QHBoxLayout()
        combo_row.setContentsMargins(0, 0, 0, 0)
        combo_row.setSpacing(8)
        combo_lbl = QLabel("Hasil analisis", cases_card)
        combo_lbl.setObjectName("mutedText")
        combo_row.addWidget(combo_lbl)
        self.exercise_combo = QComboBox(cases_card)
        self.exercise_combo.setObjectName("exportExerciseCombo")
        self.exercise_combo.setToolTip("Pilih hasil analisis yang akan diekspor")
        combo_row.addWidget(self.exercise_combo, 1)
        cases_card.add_layout(combo_row)

        self.include_evidence_check = QCheckBox(
            "Sertakan kolom bukti (evidence)", cases_card
        )
        self.include_evidence_check.setObjectName("includeEvidenceCheck")
        self.include_evidence_check.setChecked(True)
        self.include_evidence_check.setToolTip(
            "Jika aktif, ekspor menyertakan detail event pendukung"
        )
        cases_card.add_widget(self.include_evidence_check)

        self.export_cases_button = QPushButton(
            "Ekspor Daftar Case CSV...", cases_card
        )
        self.export_cases_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.export_cases_button.setToolTip("Simpan daftar case hasil analisis")
        self.export_cases_button.clicked.connect(self.export_cases_dialog)
        cases_card.add_widget(self.export_cases_button)
        content_layout.addWidget(cases_card)

        feedback_card = SectionCard("Status Ekspor", "", self.content)
        self.feedback_banner = InfoBanner(
            "info", "Belum ada aktivitas ekspor.", parent=feedback_card
        )
        self.feedback_label = self.feedback_banner.message_label
        feedback_card.add_widget(self.feedback_banner)
        content_layout.addWidget(feedback_card)
        content_layout.addStretch(1)

        layout.addWidget(self.content, 1)

    def _set_feedback(self, message: str, level: str) -> None:
        self.feedback_banner.set_level(level)
        self.feedback_banner.set_message(message)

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
            self.empty_state.setVisible(True)
            self.content.setVisible(False)
            return

        self.status_label.setText(
            f"Tersedia {len(results)} hasil analisis yang siap diekspor."
        )
        self.export_summary_button.setEnabled(True)
        self.export_cases_button.setEnabled(True)
        self.exercise_combo.setEnabled(True)
        self.empty_state.setVisible(False)
        self.content.setVisible(True)

        for result in results:
            label = f"[{result.code}] {result.title} ({result.n_cases:,} case)"
            self.exercise_combo.addItem(label, userData=result)

    def current_selected_result(self) -> AnalysisResult | None:
        return self.exercise_combo.currentData()

    def export_summary_to_path(self, path: str | Path) -> bool:
        results = self.state.all_results()
        if not results:
            self._last_error = "Tidak ada hasil analisis untuk diekspor."
            self._set_feedback(f"Gagal: {self._last_error}", "danger")
            return False
        try:
            export_summary(results, str(path))
            self._last_error = ""
            self._set_feedback(
                f"Sukses: Ringkasan {len(results)} analisis berhasil disimpan ke {path}",
                "success",
            )
            return True
        except Exception as exc:
            self._last_error = str(exc)
            self._set_feedback(
                f"Gagal mengekspor ringkasan: {exc}", "danger"
            )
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
            self._set_feedback(
                f"Sukses: {result.n_cases} case [{result.code}] "
                f"({evidence_note}) berhasil disimpan ke {path}",
                "success",
            )
            return True
        except Exception as exc:
            self._last_error = str(exc)
            self._set_feedback(
                f"Gagal mengekspor case [{result.code}]: {exc}", "danger"
            )
            return False

    def export_summary_dialog(self) -> str | None:
        if not self.state.all_results():
            return None
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Simpan Ringkasan Analisis",
            "process_mining_analysis_summary.csv",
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
        if self.export_cases_to_path(
            result, file_path, include_evidence=include_evidence
        ):
            return file_path
        return None
