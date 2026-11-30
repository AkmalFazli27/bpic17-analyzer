from __future__ import annotations

import pandas as pd
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPlainTextEdit,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from bpic17.gui.widgets.dataframe_model import DataFrameTableModel
from bpic17.models import AnalysisResult


def _metric_card(label: str, value: str = "-", parent: QWidget | None = None) -> tuple[QWidget, QLabel]:
    """Small inline metric card: returns (card_widget, value_label)."""
    card = QWidget(parent)
    card.setStyleSheet(
        "QWidget { background: #FFFFFF; border: 1px solid #E2E8F0;"
        " border-radius: 8px; }"
    )
    layout = QVBoxLayout(card)
    layout.setContentsMargins(14, 8, 14, 8)
    layout.setSpacing(2)

    lbl = QLabel(label, card)
    lbl.setStyleSheet("font-size: 8.5pt; color: #64748B; font-weight: 500; border: none;")
    layout.addWidget(lbl)

    val = QLabel(value, card)
    val.setStyleSheet("font-size: 13pt; font-weight: 700; color: #172033; border: none;")
    layout.addWidget(val)
    return card, val


class ResultPanel(QWidget):
    """Widget to display an AnalysisResult, its metrics, notes, and evidence."""

    def __init__(
        self,
        result: AnalysisResult | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._result: AnalysisResult | None = None

        self._build_ui()
        if result is not None:
            self.set_result(result)
        else:
            self.clear()

    @property
    def result(self) -> AnalysisResult | None:
        return self._result

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 4, 0, 0)
        layout.setSpacing(10)

        # Header Info (Title + Rule)
        header_widget = QWidget(self)
        hw_layout = QVBoxLayout(header_widget)
        hw_layout.setContentsMargins(0, 0, 0, 0)
        hw_layout.setSpacing(2)

        self.title_label = QLabel("-", header_widget)
        self.title_label.setObjectName("resultTitle")
        self.title_label.setStyleSheet("font-size: 11pt; font-weight: 700; color: #172033;")
        self.title_label.setWordWrap(True)
        hw_layout.addWidget(self.title_label)

        self.rule_label = QLabel("-", header_widget)
        self.rule_label.setObjectName("resultRule")
        self.rule_label.setWordWrap(True)
        self.rule_label.setStyleSheet("font-size: 9pt; color: #64748B; font-style: italic;")
        hw_layout.addWidget(self.rule_label)
        layout.addWidget(header_widget)

        # Metrics group (horizontal row of 4 compact cards)
        self.metrics_group = QGroupBox("Metrik Analisis", self)
        mg_layout = QVBoxLayout(self.metrics_group)
        mg_layout.setContentsMargins(10, 8, 10, 8)
        cards_row = QHBoxLayout()
        cards_row.setSpacing(10)

        _, self.cases_value = _metric_card("Jumlah Case", "-", self.metrics_group)
        self.cases_value.setObjectName("resultCasesValue")
        _, self.denominator_value = _metric_card("Denominator", "-", self.metrics_group)
        self.denominator_value.setObjectName("resultDenominatorValue")
        _, self.percentage_value = _metric_card("Persentase", "-", self.metrics_group)
        self.percentage_value.setObjectName("resultPercentageValue")
        _, self.mean_cycle_value = _metric_card("Mean Cycle Time", "-", self.metrics_group)
        self.mean_cycle_value.setObjectName("resultMeanCycleValue")

        cards_row.addWidget(self.cases_value.parentWidget())
        cards_row.addWidget(self.denominator_value.parentWidget())
        cards_row.addWidget(self.percentage_value.parentWidget())
        cards_row.addWidget(self.mean_cycle_value.parentWidget())
        mg_layout.addLayout(cards_row)
        layout.addWidget(self.metrics_group)

        # Notes group (hidden when no notes)
        self.notes_group = QGroupBox("Catatan & Temuan", self)
        notes_layout = QVBoxLayout(self.notes_group)
        notes_layout.setContentsMargins(10, 8, 10, 8)
        self.notes_edit = QPlainTextEdit(self.notes_group)
        self.notes_edit.setObjectName("resultNotesValue")
        self.notes_edit.setReadOnly(True)
        self.notes_edit.setMaximumHeight(70)
        notes_layout.addWidget(self.notes_edit)
        layout.addWidget(self.notes_group)

        # Evidence group (fills available vertical space)
        self.evidence_group = QGroupBox("Bukti (Evidence)", self)
        evidence_layout = QVBoxLayout(self.evidence_group)
        evidence_layout.setContentsMargins(10, 8, 10, 10)
        evidence_layout.setSpacing(6)

        self.evidence_count_label = QLabel("Tidak ada evidence.", self.evidence_group)
        self.evidence_count_label.setObjectName("evidenceCount")
        self.evidence_count_label.setStyleSheet("font-size: 9pt; color: #64748B;")
        evidence_layout.addWidget(self.evidence_count_label)

        # Empty-state friendly placeholder
        self.empty_state_label = QLabel(
            "Klik 'Jalankan Analisis' di atas untuk memulai evaluasi aturan.",
            self.evidence_group,
        )
        self.empty_state_label.setStyleSheet(
            "font-size: 9.5pt; color: #94A3B8; padding: 20px; background: #F8FAFC;"
            " border: 1px dashed #CBD5E1; border-radius: 6px;"
        )
        self.empty_state_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        evidence_layout.addWidget(self.empty_state_label)

        self.evidence_model = DataFrameTableModel(parent=self)
        self.evidence_table = QTableView(self.evidence_group)
        self.evidence_table.setObjectName("evidenceTable")
        self.evidence_table.setModel(self.evidence_model)
        self.evidence_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.evidence_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.evidence_table.setAlternatingRowColors(True)
        self.evidence_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.evidence_table.setVisible(False)
        evidence_layout.addWidget(self.evidence_table, 1)

        layout.addWidget(self.evidence_group, 1)

    def set_result(self, result: AnalysisResult | None) -> None:
        self._result = result
        if result is None:
            self.clear()
            return

        display_title = (
            f"[{result.code}] {result.title}" if result.code else result.title
        )
        self.title_label.setText(display_title or "-")
        self.rule_label.setText(f"Aturan: {result.rule}" if result.rule else "-")

        self.cases_value.setText(f"{result.n_cases:,}")
        self.denominator_value.setText(f"{result.denominator:,}")

        if result.percentage is not None:
            self.percentage_value.setText(f"{result.percentage:.2f}%")
        else:
            self.percentage_value.setText("-")

        if result.mean_cycle_days is not None:
            self.mean_cycle_value.setText(f"{result.mean_cycle_days:.2f} hari")
        else:
            self.mean_cycle_value.setText("-")

        if result.notes:
            self.notes_edit.setPlainText("\n".join(f"• {note}" for note in result.notes))
            self.notes_group.setVisible(True)
        else:
            self.notes_edit.setPlainText("-")
            self.notes_group.setVisible(False)

        evidence = result.evidence
        if evidence is not None and not evidence.empty:
            self.evidence_count_label.setText(f"{len(evidence):,} baris evidence")
            self.evidence_model.set_dataframe(evidence)
            self.evidence_table.setVisible(True)
            self.empty_state_label.setVisible(False)
        else:
            self.evidence_count_label.setText("Tidak ada evidence.")
            self.evidence_model.set_dataframe(pd.DataFrame())
            self.evidence_table.setVisible(False)
            self.empty_state_label.setText("Hasil analisis tidak menghasilkan data baris bukti.")
            self.empty_state_label.setVisible(True)

    def clear(self) -> None:
        self._result = None
        self.title_label.setText("-")
        self.rule_label.setText("-")
        self.cases_value.setText("-")
        self.denominator_value.setText("-")
        self.percentage_value.setText("-")
        self.mean_cycle_value.setText("-")
        self.notes_edit.setPlainText("")
        self.notes_group.setVisible(False)
        self.evidence_count_label.setText("Tidak ada evidence.")
        self.evidence_model.set_dataframe(pd.DataFrame())
        self.evidence_table.setVisible(False)
        self.empty_state_label.setText("Klik 'Jalankan Analisis' di atas untuk memulai evaluasi aturan.")
        self.empty_state_label.setVisible(True)
