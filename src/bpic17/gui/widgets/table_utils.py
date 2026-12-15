from __future__ import annotations

from PySide6.QtCore import QEvent, QObject, Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QHeaderView,
    QScrollArea,
    QTableView,
)


class _WheelPassThroughFilter(QObject):
    """Forward wheel events to an ancestor QScrollArea at scroll boundaries."""

    def __init__(self, table: QTableView) -> None:
        super().__init__(table)
        self._table = table

    def eventFilter(self, watched, event) -> bool:  # noqa: N802 (Qt naming)
        if event.type() != QEvent.Type.Wheel:
            return False
        vbar = self._table.verticalScrollBar()
        delta = event.angleDelta().y()
        at_limit = (
            vbar is None
            or vbar.maximum() == 0
            or (delta > 0 and vbar.value() <= vbar.minimum())
            or (delta < 0 and vbar.value() >= vbar.maximum())
        )
        if not at_limit:
            return False

        parent = self._table.parentWidget()
        while parent is not None and not isinstance(parent, QScrollArea):
            parent = parent.parentWidget()
        if parent is not None and parent.verticalScrollBar().maximum() > 0:
            QApplication.sendEvent(parent.viewport(), event)
            return True
        return False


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
    table.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerItem)
    table.setHorizontalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
    table.verticalHeader().setVisible(False)
    table.verticalHeader().setDefaultSectionSize(row_height)
    table.horizontalHeader().setHighlightSections(False)
    header = table.horizontalHeader()
    if stretch:
        header.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
    else:
        header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        header.setMinimumSectionSize(80)
        header.setStretchLastSection(False)
    if getattr(table, "_wheel_pass_filter", None) is None:
        filt = _WheelPassThroughFilter(table)
        table._wheel_pass_filter = filt  # type: ignore[attr-defined]
        table.viewport().installEventFilter(filt)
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
