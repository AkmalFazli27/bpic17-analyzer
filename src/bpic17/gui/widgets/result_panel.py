from __future__ import annotations

import pandas as pd
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFormLayout,
    QGroupBox,
    QHeaderView,
    QLabel,
    QPlainTextEdit,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from bpic17.gui.widgets.dataframe_model import DataFrameTableModel
from bpic17.models import AnalysisResult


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

        self.title_label = QLabel("-", self)
        self.title_label.setObjectName("resultTitle")
        title_font = self.title_label.font()
        title_font.setPointSize(title_font.pointSize() + 2)
        title_font.setBold(True)
        self.title_label.setFont(title_font)
        self.title_label.setWordWrap(True)
        layout.addWidget(self.title_label)

        self.rule_label = QLabel("-", self)
        self.rule_label.setObjectName("resultRule")
        self.rule_label.setWordWrap(True)
        layout.addWidget(self.rule_label)

        self.metrics_group = QGroupBox("Metrik Analisis", self)
        metrics_form = QFormLayout(self.metrics_group)

        self.cases_value = QLabel("-", self.metrics_group)
        self.cases_value.setObjectName("resultCasesValue")
        self.denominator_value = QLabel("-", self.metrics_group)
        self.denominator_value.setObjectName("resultDenominatorValue")
        self.percentage_value = QLabel("-", self.metrics_group)
        self.percentage_value.setObjectName("resultPercentageValue")
        self.mean_cycle_value = QLabel("-", self.metrics_group)
        self.mean_cycle_value.setObjectName("resultMeanCycleValue")

        metrics_form.addRow("Jumlah Case:", self.cases_value)
        metrics_form.addRow("Denominator (Total Case):", self.denominator_value)
        metrics_form.addRow("Persentase:", self.percentage_value)
        metrics_form.addRow("Mean Cycle Time:", self.mean_cycle_value)
        layout.addWidget(self.metrics_group)

        self.notes_group = QGroupBox("Catatan & Temuan", self)
        notes_layout = QVBoxLayout(self.notes_group)
        self.notes_edit = QPlainTextEdit(self.notes_group)
        self.notes_edit.setObjectName("resultNotesValue")
        self.notes_edit.setReadOnly(True)
        self.notes_edit.setMaximumHeight(90)
        notes_layout.addWidget(self.notes_edit)
        layout.addWidget(self.notes_group)

        self.evidence_group = QGroupBox("Bukti (Evidence)", self)
        evidence_layout = QVBoxLayout(self.evidence_group)

        self.evidence_count_label = QLabel("Tidak ada evidence.", self.evidence_group)
        self.evidence_count_label.setObjectName("evidenceCount")
        evidence_layout.addWidget(self.evidence_count_label)

        self.evidence_model = DataFrameTableModel(parent=self)
        self.evidence_table = QTableView(self.evidence_group)
        self.evidence_table.setObjectName("evidenceTable")
        self.evidence_table.setModel(self.evidence_model)
        self.evidence_table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )
        self.evidence_table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )
        self.evidence_table.setAlternatingRowColors(True)
        self.evidence_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        evidence_layout.addWidget(self.evidence_table)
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
        else:
            self.evidence_count_label.setText("Tidak ada evidence.")
            self.evidence_model.set_dataframe(pd.DataFrame())
            self.evidence_table.setVisible(False)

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
