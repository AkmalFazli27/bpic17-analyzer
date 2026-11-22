from __future__ import annotations

import pandas as pd
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from bpic17 import config
from bpic17.explorer.case_detail import get_case_events
from bpic17.gui.widgets.dataframe_model import DataFrameTableModel

PREFERRED_COLUMNS = [
    "position",
    "activity",
    "timestamp",
    "lifecycle",
    "resource",
    "role",
]


class TimelineView(QWidget):
    """Widget to view sequential trace events of a single case."""

    def __init__(
        self,
        events: pd.DataFrame | None = None,
        case_id: str | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._current_case_id: str | None = None
        self._events: pd.DataFrame = pd.DataFrame(columns=config.EVIDENCE_COLUMNS)

        self._build_ui()
        if events is not None:
            self.set_events(events, case_id=case_id)
        else:
            self.clear()

    @property
    def current_case_id(self) -> str | None:
        return self._current_case_id

    @property
    def events(self) -> pd.DataFrame:
        return self._events

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)

        header_layout = QHBoxLayout()
        self.case_info_label = QLabel("Belum ada case yang dipilih.", self)
        self.case_info_label.setObjectName("timelineCaseInfo")
        info_font = self.case_info_label.font()
        info_font.setBold(True)
        self.case_info_label.setFont(info_font)
        header_layout.addWidget(self.case_info_label)

        header_layout.addStretch(1)

        self.event_count_label = QLabel("0 event", self)
        self.event_count_label.setObjectName("timelineCount")
        header_layout.addWidget(self.event_count_label)
        layout.addLayout(header_layout)

        self.table_model = DataFrameTableModel(parent=self)
        self.table_view = QTableView(self)
        self.table_view.setObjectName("timelineTable")
        self.table_view.setModel(self.table_model)
        self.table_view.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )
        self.table_view.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )
        self.table_view.setAlternatingRowColors(True)
        self.table_view.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )

        layout.addWidget(self.table_view, 1)

    def load_case(self, df: pd.DataFrame, case_id: str) -> None:
        """Fetch case events from log dataframe and display them."""
        events = get_case_events(df, case_id)
        self.set_events(events, case_id=case_id)

    def set_events(
        self,
        events: pd.DataFrame | None,
        case_id: str | None = None,
    ) -> None:
        self._current_case_id = str(case_id) if case_id is not None else None

        if events is None or events.empty:
            self._events = pd.DataFrame(columns=config.EVIDENCE_COLUMNS)
            self.table_model.set_dataframe(pd.DataFrame())
            if self._current_case_id:
                self.case_info_label.setText(f"Case: {self._current_case_id}")
                self.event_count_label.setText("0 event (kosong)")
            else:
                self.case_info_label.setText("Belum ada case yang dipilih.")
                self.event_count_label.setText("0 event")
            return

        self._events = events.copy()

        # Reorder columns to preferred order if available
        available_cols = [
            c for c in PREFERRED_COLUMNS if c in self._events.columns
        ]
        other_cols = [
            c for c in self._events.columns if c not in PREFERRED_COLUMNS and c != "case_id"
        ]
        display_cols = available_cols + other_cols
        if not display_cols:
            display_cols = list(self._events.columns)

        display_df = self._events.loc[:, display_cols]
        self.table_model.set_dataframe(display_df)

        inferred_case_id = self._current_case_id
        if inferred_case_id is None and "case_id" in self._events.columns:
            first_val = self._events["case_id"].dropna().iloc[0] if not self._events["case_id"].dropna().empty else None
            if first_val is not None:
                inferred_case_id = str(first_val)
                self._current_case_id = inferred_case_id

        if inferred_case_id:
            self.case_info_label.setText(f"Case: {inferred_case_id}")
        else:
            self.case_info_label.setText("Case Detail")

        self.event_count_label.setText(f"{len(self._events):,} event")

    def clear(self) -> None:
        self._current_case_id = None
        self._events = pd.DataFrame(columns=config.EVIDENCE_COLUMNS)
        self.table_model.set_dataframe(pd.DataFrame())
        self.case_info_label.setText("Belum ada case yang dipilih.")
        self.event_count_label.setText("0 event")
