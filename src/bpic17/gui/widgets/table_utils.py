from __future__ import annotations

from PySide6.QtWidgets import QAbstractItemView, QHeaderView, QTableView


def configure_table(
    table: QTableView,
    *,
    stretch: bool = True,
    sortable: bool = False,
    row_height: int = 34,
) -> QTableView:
    """Apply the shared compact table presentation without changing data logic."""
    table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    table.setAlternatingRowColors(True)
    table.setShowGrid(False)
    table.setWordWrap(False)
    table.setSortingEnabled(sortable)
    table.verticalHeader().setVisible(False)
    table.verticalHeader().setDefaultSectionSize(row_height)
    table.horizontalHeader().setHighlightSections(False)
    header = table.horizontalHeader()
    if stretch:
        header.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
    else:
        header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        header.setMinimumSectionSize(80)
        header.setStretchLastSection(True)
    return table


def fit_table_columns(
    table: QTableView,
    *,
    padding: int = 24,
    min_width: int = 84,
    max_width: int = 360,
) -> None:
    """Resize columns to contents with extra header/cell padding so text never clips."""
    model = table.model()
    if model is None:
        return
    table.resizeColumnsToContents()
    header = table.horizontalHeader()
    header_metrics = header.fontMetrics()
    for col in range(model.columnCount()):
        header_text = str(model.headerData(col, header.orientation()) or "")
        header_w = header_metrics.horizontalAdvance(header_text) + padding + 16
        content_w = table.columnWidth(col) + padding
        target_w = max(min_width, min(max_width, max(header_w, content_w)))
        table.setColumnWidth(col, target_w)
