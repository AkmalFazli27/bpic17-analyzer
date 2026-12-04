from __future__ import annotations

import numbers
from typing import Any

import pandas as pd
from PySide6.QtCore import QAbstractTableModel, QModelIndex, QObject, Qt

COLUMN_LABELS = {
    "case_id": "Case ID",
    "case:concept:name": "Case ID",
    "activity": "Aktivitas",
    "concept:name": "Aktivitas",
    "timestamp": "Waktu",
    "time:timestamp": "Waktu",
    "lifecycle": "Lifecycle",
    "lifecycle:transition": "Lifecycle",
    "resource": "Resource",
    "org:resource": "Resource",
    "position": "Posisi",
    "role": "Role",
    "duration": "Durasi",
    "duration_days": "Durasi (hari)",
    "count": "Jumlah",
    "_order": "Urutan",
}

NUMERIC_COLUMN_NAMES = {
    "duration",
    "duration_days",
    "count",
    "jumlah",
    "position",
    "posisi",
    "_order",
    "urutan",
}


class DataFrameTableModel(QAbstractTableModel):
    """Read-only table model backed by a pandas DataFrame."""

    def __init__(
        self,
        dataframe: pd.DataFrame | None = None,
        parent: QObject | None = None,
    ) -> None:
        super().__init__(parent)
        self._dataframe = (
            dataframe.copy() if dataframe is not None else pd.DataFrame()
        )
        self._numeric_columns: set[str] = set()

    @property
    def dataframe(self) -> pd.DataFrame:
        return self._dataframe

    def set_dataframe(self, dataframe: pd.DataFrame | None) -> None:
        self.beginResetModel()
        self._dataframe = (
            dataframe.copy() if dataframe is not None else pd.DataFrame()
        )
        self.endResetModel()

    def set_numeric_columns(self, columns: list[str] | set[str]) -> None:
        self._numeric_columns = {str(column) for column in columns}
        if self._dataframe.empty:
            return
        self.headerDataChanged.emit(
            Qt.Orientation.Horizontal,
            0,
            max(0, len(self._dataframe.columns) - 1),
        )
        top_left = self.index(0, 0)
        bottom_right = self.index(
            max(0, len(self._dataframe) - 1),
            max(0, len(self._dataframe.columns) - 1),
        )
        self.dataChanged.emit(top_left, bottom_right)

    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:
        if parent.isValid():
            return 0
        return len(self._dataframe)

    def columnCount(self, parent: QModelIndex = QModelIndex()) -> int:
        if parent.isValid():
            return 0
        return len(self._dataframe.columns)

    def _column_name(self, section: int) -> str:
        if 0 <= section < len(self._dataframe.columns):
            return str(self._dataframe.columns[section])
        return ""

    def _is_numeric_column(self, section: int) -> bool:
        name = self._column_name(section)
        if name in self._numeric_columns:
            return True
        if name.casefold() in NUMERIC_COLUMN_NAMES:
            return True
        if 0 <= section < len(self._dataframe.columns):
            dtype = self._dataframe.dtypes.iloc[section]
            return pd.api.types.is_numeric_dtype(dtype)
        return False

    def data(
        self,
        index: QModelIndex,
        role: int = Qt.ItemDataRole.DisplayRole,
    ) -> Any:
        if not index.isValid():
            return None
        if role == Qt.ItemDataRole.TextAlignmentRole:
            horizontal = (
                Qt.AlignmentFlag.AlignRight
                if self._is_numeric_column(index.column())
                else Qt.AlignmentFlag.AlignLeft
            )
            return int(horizontal | Qt.AlignmentFlag.AlignVCenter)
        if role not in (
            Qt.ItemDataRole.DisplayRole,
            Qt.ItemDataRole.ToolTipRole,
        ):
            return None

        value = self._dataframe.iat[index.row(), index.column()]
        if pd.isna(value):
            return ""
        if isinstance(value, numbers.Integral):
            return f"{int(value):,}"
        if isinstance(value, numbers.Real):
            return f"{float(value):.2f}"
        return str(value)

    def headerData(
        self,
        section: int,
        orientation: Qt.Orientation,
        role: int = Qt.ItemDataRole.DisplayRole,
    ) -> Any:
        if orientation == Qt.Orientation.Horizontal:
            if role == Qt.ItemDataRole.TextAlignmentRole:
                horizontal = (
                    Qt.AlignmentFlag.AlignRight
                    if self._is_numeric_column(section)
                    else Qt.AlignmentFlag.AlignLeft
                )
                return int(horizontal | Qt.AlignmentFlag.AlignVCenter)
            if role != Qt.ItemDataRole.DisplayRole:
                return None
            name = self._column_name(section)
            return COLUMN_LABELS.get(name, name.replace("_", " ").title())
        if role != Qt.ItemDataRole.DisplayRole:
            return None
        return section + 1
