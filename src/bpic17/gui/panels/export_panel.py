from __future__ import annotations

from pathlib import Path

import pandas as pd
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from bpic17 import config
from bpic17.core.overview import build_overview
from bpic17.export.exporter import export_event_log_xes
from bpic17.filters.variation_filter import extract_variants
from bpic17.gui.state import AppState, DatasetStatus
from bpic17.gui.widgets.empty_state import EmptyState
from bpic17.gui.widgets.info_banner import InfoBanner
from bpic17.gui.widgets.page_header import PageHeader
from bpic17.gui.widgets.scroll_page import use_scroll_page
from bpic17.gui.widgets.section_card import SectionCard
from bpic17.gui.workers import WorkerRunner


class ExportPanel(QWidget):
    """Panel for exporting active event logs, process summaries, and variants to CSV."""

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
        self._last_error = ""

        self._build_ui()
        self.state.dataset_changed.connect(self._on_dataset_changed)
        self.state.overview_changed.connect(self._on_dataset_changed)
        self._on_dataset_changed()

    @property
    def runner(self) -> WorkerRunner:
        return self._runner

    @property
    def last_error(self) -> str:
        return self._last_error

    def _build_ui(self) -> None:
        layout = use_scroll_page(self, content_min_height=620)

        self.header = PageHeader(
            "Export Data",
            "Simpan event log aktif (termasuk efek filter), ringkasan statistik proses, atau daftar varian trace ke file CSV.",
            self,
        )
        layout.addWidget(self.header)

        self.status_label = QLabel(
            "Belum ada dataset yang siap diekspor.", self
        )
        self.status_label.setObjectName("mutedText")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)

        self.empty_state = EmptyState(
            icon="⇩",
            title="Belum ada data untuk diekspor",
            description=(
                "Impor dataset XES terlebih dahulu. Setelah itu kamu dapat "
                "mengekspor event log aktif (hasil filter), statistik, dan varian ke CSV."
            ),
            action_text="Buka halaman Dataset",
            parent=self,
        )
        self.empty_state.action_clicked.connect(self.dataset_requested)
        layout.addWidget(self.empty_state)

        self.content = QWidget(self)
        content_layout = QVBoxLayout(self.content)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(16)

        log_card = SectionCard(
            "Ekspor Event Log Aktif",
            "Menyimpan seluruh event dari dataset aktif (termasuk efek filter yang sedang diterapkan).",
            self.content,
        )
        log_desc = QLabel(
            "Simpan ke CSV (UTF-8 BOM) untuk analisis spreadsheet atau format XES (.xes) untuk dimuat kembali sebagai sublog.",
            log_card,
        )
        log_desc.setObjectName("mutedText")
        log_desc.setWordWrap(True)
        log_card.add_widget(log_desc)

        log_btn_row = QHBoxLayout()
        log_btn_row.setContentsMargins(0, 0, 0, 0)
        log_btn_row.setSpacing(8)

        self.export_log_button = QPushButton(
            "Ekspor Event Log CSV...", log_card
        )
        self.export_log_button.setProperty("variant", "primary")
        self.export_log_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.export_log_button.setToolTip("Simpan event log aktif ke file CSV")
        self.export_log_button.clicked.connect(self.export_log_dialog)
        log_btn_row.addWidget(self.export_log_button, 1)

        self.export_xes_button = QPushButton(
            "Ekspor Event Log XES...", log_card
        )
        self.export_xes_button.setObjectName("exportXesButton")
        self.export_xes_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.export_xes_button.setToolTip("Simpan sublog event aktif ke file XES (.xes)")
        self.export_xes_button.clicked.connect(self.export_xes_dialog)
        log_btn_row.addWidget(self.export_xes_button, 1)

        log_card.add_layout(log_btn_row)
        content_layout.addWidget(log_card)

        overview_card = SectionCard(
            "Ekspor Statistik Proses",
            "Pilih jenis ringkasan statistik yang ingin disimpan ke spreadsheet.",
            self.content,
        )
        combo_row = QHBoxLayout()
        combo_row.setContentsMargins(0, 0, 0, 0)
        combo_row.setSpacing(8)
        combo_lbl = QLabel("Jenis ringkasan", overview_card)
        combo_lbl.setObjectName("mutedText")
        combo_row.addWidget(combo_lbl)
        self.overview_combo = QComboBox(overview_card)
        self.overview_combo.setObjectName("exportOverviewCombo")
        self.overview_combo.addItem("Distribusi Aktivitas", userData="activities")
        self.overview_combo.addItem("Durasi per Case (hari)", userData="durations")
        combo_row.addWidget(self.overview_combo, 1)
        overview_card.add_layout(combo_row)

        self.export_overview_button = QPushButton(
            "Ekspor Statistik CSV...", overview_card
        )
        self.export_overview_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.export_overview_button.setToolTip("Simpan tabel statistik proses ke CSV")
        self.export_overview_button.clicked.connect(self.export_overview_dialog)
        overview_card.add_widget(self.export_overview_button)
        content_layout.addWidget(overview_card)

        variants_card = SectionCard(
            "Ekspor Daftar Varian Trace",
            "Menyimpan pola urutan aktivitas beserta jumlah case dan persentasenya.",
            self.content,
        )
        variants_desc = QLabel(
            "Kolom: variant_id, case_count, case_pct, trace_length, trace_pattern.",
            variants_card,
        )
        variants_desc.setObjectName("mutedText")
        variants_desc.setWordWrap(True)
        variants_card.add_widget(variants_desc)

        self.export_variants_button = QPushButton(
            "Ekspor Varian CSV...", variants_card
        )
        self.export_variants_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.export_variants_button.setToolTip("Simpan daftar varian trace ke CSV")
        self.export_variants_button.clicked.connect(self.export_variants_dialog)
        variants_card.add_widget(self.export_variants_button)
        content_layout.addWidget(variants_card)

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

    def _on_dataset_changed(self) -> None:
        df = self.state.df
        has_data = self.state.has_dataset and df is not None and not df.empty

        self.export_log_button.setEnabled(has_data)
        self.export_xes_button.setEnabled(has_data)
        self.export_overview_button.setEnabled(has_data)
        self.export_variants_button.setEnabled(has_data)
        self.overview_combo.setEnabled(has_data)

        if not has_data:
            if self.state.dataset_status is DatasetStatus.LOADING:
                self.status_label.setText("Memuat dataset...")
            else:
                self.status_label.setText(
                    "Belum ada dataset yang siap diekspor. Impor dataset terlebih dahulu."
                )
            self.empty_state.setVisible(
                self.state.dataset_status is not DatasetStatus.LOADING
            )
            self.content.setVisible(False)
            return

        assert df is not None
        self.status_label.setText(
            f"Siap mengekspor {len(df):,} event dari dataset aktif."
        )
        self.empty_state.setVisible(False)
        self.content.setVisible(True)

    def export_log_to_path(self, path: str | Path) -> bool:
        df = self.state.df
        if not self.state.has_dataset or df is None or df.empty:
            self._last_error = "Tidak ada event log aktif untuk diekspor."
            self._set_feedback(f"Gagal: {self._last_error}", "danger")
            return False
        try:
            target = Path(path)
            target.parent.mkdir(parents=True, exist_ok=True)
            export_df = df.drop(
                columns=[config.ORIGINAL_TIMESTAMP], errors="ignore"
            )
            export_df.to_csv(target, index=False, encoding="utf-8-sig")
            self._last_error = ""
            self._set_feedback(
                f"Sukses: {len(df):,} event berhasil disimpan ke {target}",
                "success",
            )
            return True
        except Exception as exc:
            self._last_error = str(exc)
            self._set_feedback(f"Gagal mengekspor event log: {exc}", "danger")
            return False

    def export_xes_to_path(self, path: str | Path) -> bool:
        df = self.state.df
        if not self.state.has_dataset or df is None or df.empty:
            self._last_error = "Tidak ada event log aktif untuk diekspor."
            self._set_feedback(f"Gagal: {self._last_error}", "danger")
            return False
        try:
            saved = export_event_log_xes(df, path)
            self._last_error = ""
            self._set_feedback(
                f"Sukses: {len(df):,} event berhasil diekspor ke XES {saved}",
                "success",
            )
            return True
        except Exception as exc:
            self._last_error = str(exc)
            self._set_feedback(f"Gagal mengekspor XES: {exc}", "danger")
            return False

    def export_overview_to_path(self, kind: str, path: str | Path) -> bool:
        df = self.state.df
        if not self.state.has_dataset or df is None or df.empty:
            self._last_error = "Tidak ada dataset aktif untuk diekspor."
            self._set_feedback(f"Gagal: {self._last_error}", "danger")
            return False
        try:
            overview = self.state.overview or build_overview(df)
            if kind == "durations":
                table = overview.case_durations.copy()
                label = "durasi case"
            else:
                table = overview.activity_counts.rename_axis("activity").reset_index(
                    name="count"
                )
                label = "distribusi aktivitas"

            target = Path(path)
            target.parent.mkdir(parents=True, exist_ok=True)
            table.to_csv(target, index=False, encoding="utf-8-sig")
            self._last_error = ""
            self._set_feedback(
                f"Sukses: Ringkasan {label} ({len(table):,} baris) disimpan ke {target}",
                "success",
            )
            return True
        except Exception as exc:
            self._last_error = str(exc)
            self._set_feedback(f"Gagal mengekspor statistik: {exc}", "danger")
            return False

    def export_variants_to_path(self, path: str | Path) -> bool:
        df = self.state.df
        if not self.state.has_dataset or df is None or df.empty:
            self._last_error = "Tidak ada dataset aktif untuk diekspor."
            self._set_feedback(f"Gagal: {self._last_error}", "danger")
            return False
        try:
            _, variants = extract_variants(df)
            rows = [
                {
                    "variant_id": v.variant_id,
                    "case_count": v.case_count,
                    "case_pct": round(v.case_pct, 4),
                    "trace_length": len(v.activities),
                    "trace_pattern": " -> ".join(v.activities),
                }
                for v in variants
            ]
            table = pd.DataFrame(rows)
            target = Path(path)
            target.parent.mkdir(parents=True, exist_ok=True)
            table.to_csv(target, index=False, encoding="utf-8-sig")
            self._last_error = ""
            self._set_feedback(
                f"Sukses: {len(variants):,} varian trace berhasil disimpan ke {target}",
                "success",
            )
            return True
        except Exception as exc:
            self._last_error = str(exc)
            self._set_feedback(f"Gagal mengekspor varian: {exc}", "danger")
            return False

    def export_log_dialog(self) -> str | None:
        if not self.state.has_dataset or self.state.df is None:
            return None
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Simpan Event Log Aktif",
            "event_log_aktif.csv",
            "CSV Files (*.csv);;All Files (*)",
        )
        if not file_path:
            return None
        if self.export_log_to_path(file_path):
            return file_path
        return None

    def export_xes_dialog(self) -> str | None:
        if not self.state.has_dataset or self.state.df is None:
            return None
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Simpan Event Log Aktif (XES)",
            "event_log_aktif.xes",
            "XES Files (*.xes);;All Files (*)",
        )
        if not file_path:
            return None
        if self.export_xes_to_path(file_path):
            return file_path
        return None

    def export_overview_dialog(self) -> str | None:
        if not self.state.has_dataset or self.state.df is None:
            return None
        kind = str(self.overview_combo.currentData() or "activities")
        default_name = (
            "durasi_case.csv" if kind == "durations" else "distribusi_aktivitas.csv"
        )
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Simpan Statistik Proses",
            default_name,
            "CSV Files (*.csv);;All Files (*)",
        )
        if not file_path:
            return None
        if self.export_overview_to_path(kind, file_path):
            return file_path
        return None

    def export_variants_dialog(self) -> str | None:
        if not self.state.has_dataset or self.state.df is None:
            return None
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Simpan Daftar Varian Trace",
            "varian_trace.csv",
            "CSV Files (*.csv);;All Files (*)",
        )
        if not file_path:
            return None
        if self.export_variants_to_path(file_path):
            return file_path
        return None
