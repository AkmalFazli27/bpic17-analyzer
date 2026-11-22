from __future__ import annotations

import pandas as pd
from PySide6.QtCore import QItemSelection, Signal
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from bpic17.gui.widgets.dataframe_model import DataFrameTableModel


class CaseTable(QWidget):
    """Efficient case table backed by DataFrameTableModel with case search."""

    case_selected = Signal(str)

    def __init__(
        self,
        cases: list[str] | pd.DataFrame | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._raw_df: pd.DataFrame = pd.DataFrame(columns=["case_id"])
        self._last_emitted_case: str | None = None

        self._build_ui()
        if cases is not None:
            self.set_cases(cases)
        else:
            self.clear()

    @property
    def raw_dataframe(self) -> pd.DataFrame:
        return self._raw_df

    @property
    def filtered_dataframe(self) -> pd.DataFrame:
        return self._filtered_df

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)

        search_layout = QHBoxLayout()
        self.search_input = QLineEdit(self)
        self.search_input.setObjectName("caseSearchInput")
        self.search_input.setPlaceholderText("Cari case ID...")
        self.search_input.setClearButtonEnabled(True)
        self.search_input.textChanged.connect(self._on_search_changed)
        search_layout.addWidget(self.search_input)

        self.count_label = QLabel("0 case", self)
        self.count_label.setObjectName("caseCountLabel")
        search_layout.addWidget(self.count_label)
        layout.addLayout(search_layout)

        self.table_model = DataFrameTableModel(parent=self)
        self.table_view = QTableView(self)
        self.table_view.setObjectName("caseTableView")
        self.table_view.setModel(self.table_model)
        self.table_view.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )
        self.table_view.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )
        self.table_view.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )
        self.table_view.setAlternatingRowColors(True)
        self.table_view.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )

        selection_model = self.table_view.selectionModel()
        if selection_model is not None:
            selection_model.selectionChanged.connect(self._on_selection_changed)

        layout.addWidget(self.table_view, 1)

    def set_cases(self, cases: list[str] | pd.DataFrame | None) -> None:
        if cases is None:
            self._raw_df = pd.DataFrame(columns=["case_id"])
        elif isinstance(cases, pd.DataFrame):
            self._raw_df = cases.copy()
            if self._raw_df.empty and "case_id" not in self._raw_df.columns:
                self._raw_df = pd.DataFrame(columns=["case_id"])
            elif "case_id" not in self._raw_df.columns and len(self._raw_df.columns) > 0:
                # rename first column if appropriate or leave as is
                self._raw_df = self._raw_df.copy()
                self._raw_df.rename(
                    columns={self._raw_df.columns[0]: "case_id"}, inplace=True
                )
        else:
            clean_ids = [str(c) for c in cases]
            self._raw_df = pd.DataFrame({"case_id": clean_ids})

        self._apply_filter()

    def set_filter(self, query: str) -> None:
        self.search_input.setText(query)

    def filter_text(self) -> str:
        return self.search_input.text()

    def _on_search_changed(self, text: str) -> None:
        self._apply_filter()

    def _apply_filter(self) -> None:
        query = self.search_input.text().strip().casefold()
        if self._raw_df.empty:
            self._filtered_df = self._raw_df.copy()
        elif not query:
            self._filtered_df = self._raw_df.copy()
        else:
            col_name = "case_id" if "case_id" in self._raw_df.columns else self._raw_df.columns[0]
            col_series = self._raw_df[col_name].astype("string")
            mask = col_series.str.contains(query, case=False, na=False, regex=False)
            self._filtered_df = self._raw_df.loc[mask].reset_index(drop=True)

        self.table_model.set_dataframe(self._filtered_df)

        total_count = len(self._raw_df)
        filtered_count = len(self._filtered_df)
        if total_count == filtered_count:
            self.count_label.setText(f"{total_count:,} case")
        else:
            self.count_label.setText(f"{filtered_count:,} / {total_count:,} case")

    def _on_selection_changed(
        self,
        selected: QItemSelection,
        deselected: QItemSelection,
    ) -> None:
        indexes = self.table_view.selectionModel().selectedRows()
        if not indexes:
            self._last_emitted_case = None
            return
        row = indexes[0].row()
        if 0 <= row < len(self._filtered_df):
            col_name = "case_id" if "case_id" in self._filtered_df.columns else self._filtered_df.columns[0]
            case_id = str(self._filtered_df.iat[row, self._filtered_df.columns.get_loc(col_name)])
            if case_id != self._last_emitted_case:
                self._last_emitted_case = case_id
                self.case_selected.emit(case_id)

    def selected_case(self) -> str | None:
        indexes = self.table_view.selectionModel().selectedRows()
        if not indexes:
            return None
        row = indexes[0].row()
        if 0 <= row < len(self._filtered_df):
            col_name = "case_id" if "case_id" in self._filtered_df.columns else self._filtered_df.columns[0]
            return str(self._filtered_df.iat[row, self._filtered_df.columns.get_loc(col_name)])
        return None

    def select_case_id(self, case_id: str) -> bool:
        """Programmatically select row with matching case_id."""
        if self._filtered_df.empty:
            return False
        col_name = "case_id" if "case_id" in self._filtered_df.columns else self._filtered_df.columns[0]
        matches = self._filtered_df.index[
            self._filtered_df[col_name].astype(str) == str(case_id)
        ].tolist()
        if matches:
            row = matches[0]
            self.table_view.selectRow(row)
            return True
        return False

    def clear(self) -> None:
        self.search_input.clear()
        self._raw_df = pd.DataFrame(columns=["case_id"])
        self._filtered_df = pd.DataFrame(columns=["case_id"])
        self.table_model.set_dataframe(self._filtered_df)
        self.count_label.setText("0 case")
