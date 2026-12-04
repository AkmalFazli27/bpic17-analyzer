from __future__ import annotations

import math

from PySide6.QtCore import QEvent, QMargins, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPen
from PySide6.QtWidgets import QToolTip, QVBoxLayout, QWidget

from bpic17.gui.style import theme_tokens

try:  # pragma: no cover - depends on the optional QtCharts package
    from PySide6.QtCharts import (
        QBarCategoryAxis,
        QBarSeries,
        QBarSet,
        QChart,
        QChartView,
        QValueAxis,
    )

    HAS_QTCHARTS = True
except ImportError:  # pragma: no cover - exercised on the target environment
    HAS_QTCHARTS = False


def _nice_axis_max(value: float, steps: int = 4) -> tuple[float, list[float]]:
    """Compute a clean Y-axis ceiling and evenly spaced tick values."""
    if value <= 0:
        return float(steps), [float(i) for i in range(steps + 1)]
    raw_step = value / steps
    magnitude = 10 ** math.floor(math.log10(raw_step))
    residual = raw_step / magnitude
    if residual <= 1.0:
        nice_step = 1.0 * magnitude
    elif residual <= 2.0:
        nice_step = 2.0 * magnitude
    elif residual <= 2.5:
        nice_step = 2.5 * magnitude
    elif residual <= 5.0:
        nice_step = 5.0 * magnitude
    else:
        nice_step = 10.0 * magnitude
    nice_max = nice_step * steps
    while nice_max < value:
        nice_max += nice_step
    ticks = [nice_step * i for i in range(int(round(nice_max / nice_step)) + 1)]
    return nice_max, ticks


class BarChartWidget(QWidget):
    """Bar chart that uses QtCharts when present and paints a crisp custom fallback."""

    def __init__(
        self,
        *,
        horizontal: bool = False,
        value_suffix: str = "",
        x_title: str = "",
        y_title: str = "",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.horizontal = horizontal
        self.value_suffix = value_suffix
        self.x_title = x_title
        self.y_title = y_title
        self._labels: list[str] = []
        self._values: list[float] = []
        self._hover_items: list[tuple[QRectF, str]] = []
        self._chart_view = None
        self._chart = None
        self.setMouseTracking(True)
        self.setMinimumHeight(280 if horizontal else 260)

        if HAS_QTCHARTS:
            self._install_qt_chart()

    def _install_qt_chart(self) -> None:
        self._chart = QChart()
        self._chart.setBackgroundVisible(False)
        self._chart.setPlotAreaBackgroundVisible(False)
        self._chart.legend().hide()
        self._chart.setMargins(QMargins(0, 0, 0, 0))
        self._chart_view = QChartView(self._chart, self)
        self._chart_view.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        self._chart_view.setStyleSheet("background: transparent;")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self._chart_view)

    def set_data(self, labels: list[str], values: list[float]) -> None:
        self._labels = [str(label) for label in labels]
        self._values = [float(value) for value in values]
        if self.horizontal:
            self.setMinimumHeight(max(260, len(self._values) * 28 + 12))
        if self._chart_view is not None:
            self._update_qt_chart()
        self.update()

    def refresh_theme(self) -> None:
        if self._chart_view is not None:
            self._update_qt_chart()
        self.update()

    def event(self, ev: QEvent) -> bool:
        if ev.type() == QEvent.Type.ToolTip and self._hover_items:
            pos = ev.pos()
            for rect, tip in self._hover_items:
                if rect.contains(pos):
                    QToolTip.showText(ev.globalPos(), tip, self)
                    return True
            QToolTip.hideText()
            return True
        return super().event(ev)

    def _update_qt_chart(self) -> None:
        if self._chart is None:
            return
        tokens = theme_tokens()
        self._chart.removeAllSeries()
        for axis in list(self._chart.axes()):
            self._chart.removeAxis(axis)

        if not self._labels or not self._values:
            return

        bar_set = QBarSet("Nilai")
        bar_set.append(self._values)
        primary = QColor(tokens["primary"])
        bar_set.setColor(primary)
        bar_set.setBorderColor(primary)
        bar_set.setLabelColor(QColor(tokens["text"]))

        series = QBarSeries()
        series.append(bar_set)
        self._chart.addSeries(series)

        axis_x = QBarCategoryAxis()
        axis_x.append(self._labels)
        axis_x.setLabelsColor(QColor(tokens["text_subtle"]))
        axis_x.setGridLineVisible(False)
        axis_x.setLinePenColor(QColor(tokens["border"]))
        if self.x_title:
            axis_x.setTitleText(self.x_title)
        if self.horizontal:
            axis_x.setLabelsAngle(-35)
        self._chart.addAxis(axis_x, Qt.AlignmentFlag.AlignBottom)
        series.attachAxis(axis_x)

        axis_y = QValueAxis()
        maximum = max(self._values) if self._values else 1.0
        axis_y.setRange(0, maximum * 1.15 if maximum > 0 else 1)
        axis_y.setLabelsColor(QColor(tokens["text_subtle"]))
        axis_y.setGridLineColor(QColor(tokens["border"]))
        axis_y.setLinePenColor(QColor(tokens["border"]))
        if self.y_title:
            axis_y.setTitleText(self.y_title)
        self._chart.addAxis(axis_y, Qt.AlignmentFlag.AlignLeft)
        series.attachAxis(axis_y)

    def paintEvent(self, event) -> None:  # noqa: N802 (Qt naming)
        if self._chart_view is not None:
            super().paintEvent(event)
            return
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        tokens = theme_tokens()
        self._paint_fallback(painter, tokens)
        painter.end()

    def _paint_fallback(self, painter: QPainter, tokens: dict[str, str]) -> None:
        self._hover_items = []
        rect = self.rect().adjusted(6, 6, -6, -6)
        if not self._labels or not self._values:
            painter.setPen(QColor(tokens["text_subtle"]))
            painter.drawText(
                rect,
                Qt.AlignmentFlag.AlignCenter,
                "Belum ada data untuk digambarkan.",
            )
            return

        if self.horizontal:
            self._paint_horizontal_bars(painter, rect, tokens)
        else:
            self._paint_vertical_histogram(painter, rect, tokens)

    def _paint_horizontal_bars(
        self,
        painter: QPainter,
        rect: QRectF | object,
        tokens: dict[str, str],
    ) -> None:
        label_font = QFont(self.font())
        label_font.setPointSizeF(8.5)
        label_metrics = QFontMetrics(label_font)

        value_font = QFont(self.font())
        value_font.setPointSizeF(9.0)
        value_font.setBold(True)
        value_metrics = QFontMetrics(value_font)

        max_value = max(self._values) or 1.0
        max_val_text = f"{max_value:,.0f}{self.value_suffix}"
        value_width = max(68, value_metrics.horizontalAdvance(max_val_text) + 12)
        label_width = max(110, int(rect.width() * 0.40))
        bar_left = rect.left() + label_width + 10
        bar_width = max(24, rect.width() - label_width - value_width - 16)

        row_height = rect.height() / max(1, len(self._values))
        bar_height = max(10.0, min(14.0, row_height * 0.46))
        text_box_height = max(row_height - 2.0, float(label_metrics.height() + 6))

        for index, (label, value) in enumerate(zip(self._labels, self._values)):
            center_y = rect.top() + row_height * (index + 0.5)
            row_rect = QRectF(rect.left(), rect.top() + row_height * index, rect.width(), row_height)
            self._hover_items.append((row_rect, f"{label} ({value:,.0f}{self.value_suffix})"))

            elided = label_metrics.elidedText(
                label,
                Qt.TextElideMode.ElideMiddle,
                label_width,
            )
            painter.setFont(label_font)
            painter.setPen(QColor(tokens["text"]))
            painter.drawText(
                QRectF(
                    rect.left(),
                    center_y - text_box_height / 2,
                    label_width,
                    text_box_height,
                ),
                int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter),
                elided,
            )

            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(tokens["border"]))
            painter.drawRoundedRect(
                QRectF(bar_left, center_y - bar_height / 2, bar_width, bar_height),
                4,
                4,
            )
            filled = bar_width * (value / max_value if max_value else 0)
            if filled > 0:
                painter.setBrush(QColor(tokens["primary"]))
                painter.drawRoundedRect(
                    QRectF(bar_left, center_y - bar_height / 2, filled, bar_height),
                    4,
                    4,
                )

            painter.setFont(value_font)
            painter.setPen(QColor(tokens["text"]))
            value_text = f"{value:,.0f}{self.value_suffix}"
            painter.drawText(
                QRectF(
                    bar_left + bar_width + 8,
                    center_y - text_box_height / 2,
                    value_width,
                    text_box_height,
                ),
                int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter),
                value_text,
            )

    def _paint_vertical_histogram(
        self,
        painter: QPainter,
        rect: QRectF | object,
        tokens: dict[str, str],
    ) -> None:
        axis_font = QFont(self.font())
        axis_font.setPointSizeF(7.8)
        axis_metrics = QFontMetrics(axis_font)

        title_font = QFont(self.font())
        title_font.setPointSizeF(8.2)
        title_font.setBold(True)

        count_font = QFont(self.font())
        count_font.setPointSizeF(8.0)
        count_font.setBold(True)
        count_metrics = QFontMetrics(count_font)

        raw_max = max(self._values) if self._values else 0.0
        nice_max, ticks = _nice_axis_max(raw_max, steps=4)

        max_tick_w = max(axis_metrics.horizontalAdvance(f"{int(round(t)):,}") for t in ticks)
        y_title_space = 18.0 if self.y_title else 0.0
        left_margin = y_title_space + max_tick_w + 10.0
        top_margin = float(count_metrics.height() + 8)
        x_label_h = float(axis_metrics.height() + 6)
        x_title_h = float(axis_metrics.height() + 6) if self.x_title else 0.0
        bottom_margin = x_label_h + x_title_h + 4.0

        plot = QRectF(
            rect.left() + left_margin,
            rect.top() + top_margin,
            max(40.0, rect.width() - left_margin - 8.0),
            max(40.0, rect.height() - top_margin - bottom_margin),
        )

        # Horizontal gridlines and Y-axis ticks
        grid_pen = QPen(QColor(tokens["border"]), 1)
        painter.setFont(axis_font)
        for tick in ticks:
            frac = tick / nice_max if nice_max else 0.0
            y = plot.bottom() - plot.height() * frac
            painter.setPen(grid_pen)
            painter.drawLine(int(plot.left()), int(y), int(plot.right()), int(y))

            painter.setPen(QColor(tokens["text_subtle"]))
            painter.drawText(
                QRectF(
                    rect.left() + y_title_space,
                    y - axis_metrics.height() / 2 - 1,
                    max_tick_w + 4,
                    axis_metrics.height() + 2,
                ),
                int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter),
                f"{int(round(tick)):,}",
            )

        # Y-axis line & X-axis baseline
        axis_pen = QPen(QColor(tokens["border_strong"]), 1)
        painter.setPen(axis_pen)
        painter.drawLine(int(plot.left()), int(plot.top()), int(plot.left()), int(plot.bottom()))
        painter.drawLine(int(plot.left()), int(plot.bottom()), int(plot.right()), int(plot.bottom()))

        # Y-axis title (rotated -90 deg)
        if self.y_title:
            painter.save()
            painter.setFont(title_font)
            painter.setPen(QColor(tokens["text_muted"]))
            painter.translate(rect.left() + 12, plot.center().y())
            painter.rotate(-90)
            painter.drawText(
                QRectF(-plot.height() / 2, -12, plot.height(), 18),
                int(Qt.AlignmentFlag.AlignCenter),
                self.y_title,
            )
            painter.restore()

        # Bars, count labels above bars, and X-axis category labels
        slot = plot.width() / max(1, len(self._values))
        bar_width = max(8.0, min(38.0, slot * 0.58))
        for index, (label, value) in enumerate(zip(self._labels, self._values)):
            height = plot.height() * (value / nice_max if nice_max else 0.0)
            x = plot.left() + slot * index + (slot - bar_width) / 2
            y = plot.bottom() - height

            slot_rect = QRectF(plot.left() + slot * index, plot.top(), slot, plot.height() + x_label_h)
            self._hover_items.append((slot_rect, f"Durasi {label} hari: {int(round(value)):,} case"))

            if height > 0:
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QColor(tokens["primary"]))
                painter.drawRoundedRect(QRectF(x, y, bar_width, height), 3, 3)

            # Case count above bar
            count_text = f"{int(round(value)):,}"
            painter.setFont(count_font)
            painter.setPen(QColor(tokens["text"] if value > 0 else tokens["text_subtle"]))
            painter.drawText(
                QRectF(
                    plot.left() + slot * index - 2,
                    y - count_metrics.height() - 2,
                    slot + 4,
                    count_metrics.height() + 2,
                ),
                int(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignBottom),
                count_text,
            )

            # X-axis bin label
            painter.setFont(axis_font)
            painter.setPen(QColor(tokens["text_subtle"]))
            text = axis_metrics.elidedText(label, Qt.TextElideMode.ElideRight, int(slot) - 2)
            painter.drawText(
                QRectF(
                    plot.left() + slot * index,
                    plot.bottom() + 4,
                    slot,
                    x_label_h - 2,
                ),
                int(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop),
                text,
            )

        # X-axis title
        if self.x_title:
            painter.setFont(title_font)
            painter.setPen(QColor(tokens["text_muted"]))
            painter.drawText(
                QRectF(plot.left(), plot.bottom() + x_label_h + 2, plot.width(), x_title_h),
                int(Qt.AlignmentFlag.AlignCenter),
                self.x_title,
            )
