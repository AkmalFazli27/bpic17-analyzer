from __future__ import annotations

from PySide6.QtCore import QEvent, QObject, QPoint, Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QHeaderView,
    QScrollArea,
    QTableView,
)


class _WheelPassThroughFilter(QObject):
    """Handle horizontal wheel/drag panning and forward vertical wheel at limits."""

    _DRAG_THRESHOLD_PX = 5

    def __init__(self, table: QTableView) -> None:
        super().__init__(table)
        self._table = table
        self._press_pos: QPoint | None = None
        self._start_hval: int = 0
        self._dragging: bool = False

    def _can_scroll_horizontal(self) -> bool:
        hbar = self._table.horizontalScrollBar()
        return hbar is not None and hbar.maximum() > 0

    def eventFilter(self, watched, event) -> bool:  # noqa: N802 (Qt naming)
        etype = event.type()

        if etype == QEvent.Type.MouseButtonPress and event.button() == Qt.MouseButton.LeftButton:
            if self._can_scroll_horizontal():
                hbar = self._table.horizontalScrollBar()
                self._press_pos = event.position().toPoint()
                self._start_hval = hbar.value() if hbar is not None else 0
                self._dragging = False
            else:
                self._press_pos = None
                self._dragging = False
            return False

        if etype == QEvent.Type.MouseMove and self._press_pos is not None:
            if not (event.buttons() & Qt.MouseButton.LeftButton):
                self._press_pos = None
                if self._dragging:
                    self._dragging = False
                    self._table.viewport().unsetCursor()
                return False
            pos = event.position().toPoint()
            dx = pos.x() - self._press_pos.x()
            if not self._dragging and abs(dx) >= self._DRAG_THRESHOLD_PX:
                self._dragging = True
                self._table.viewport().setCursor(Qt.CursorShape.ClosedHandCursor)
            if self._dragging:
                hbar = self._table.horizontalScrollBar()
                if hbar is not None:
                    hbar.setValue(self._start_hval - dx)
                event.accept()
                return True
            return False

        if etype == QEvent.Type.MouseButtonRelease and event.button() == Qt.MouseButton.LeftButton:
            was_dragging = self._dragging
            self._press_pos = None
            self._dragging = False
            if was_dragging:
                self._table.viewport().unsetCursor()
                event.accept()
                return True
            return False

        if etype != QEvent.Type.Wheel:
            return False

        hbar = self._table.horizontalScrollBar()
        delta_x = event.angleDelta().x()
        delta_y = event.angleDelta().y()
        shift_held = bool(event.modifiers() & Qt.KeyboardModifier.ShiftModifier)

        if hbar is not None and hbar.maximum() > 0:
            if delta_x != 0:
                hbar.setValue(hbar.value() - delta_x)
                event.accept()
                return True
            if shift_held and delta_y != 0:
                hbar.setValue(hbar.value() - delta_y)
                event.accept()
                return True

        vbar = self._table.verticalScrollBar()
        at_limit = (
            vbar is None
            or vbar.maximum() == 0
            or (delta_y > 0 and vbar.value() <= vbar.minimum())
            or (delta_y < 0 and vbar.value() >= vbar.maximum())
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
