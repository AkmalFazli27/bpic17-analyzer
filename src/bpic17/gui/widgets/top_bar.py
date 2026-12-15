from __future__ import annotations

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from bpic17.gui.style import current_theme, theme_tokens
from bpic17.gui.widgets.icons import svg_icon


class ElidedLabel(QLabel):
    """QLabel that elides its full text to the available width."""

    def __init__(self, text: str = "", parent: QWidget | None = None) -> None:
        super().__init__(text, parent)
        self._full_text = text
        self._update_elide()

    def setText(self, text: str) -> None:  # noqa: N802 (Qt naming)
        self._full_text = text
        super().setText(text)
        self._update_elide()

    def full_text(self) -> str:
        return self._full_text

    def resizeEvent(self, event) -> None:  # noqa: N802 (Qt naming)
        super().resizeEvent(event)
        self._update_elide()

    def _update_elide(self) -> None:
        if not hasattr(self, "_full_text"):
            return
        width = max(0, self.width() - 2)
        elided = self.fontMetrics().elidedText(
            self._full_text, Qt.TextElideMode.ElideMiddle, width
        )
        super().setText(elided)


class BadgedFilterButton(QPushButton):
    """Filter button with a small count badge pinned to the right edge."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__("Filter", parent)
        self.setObjectName("topFilterButton")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip("Buka drawer filter")
        self.setIconSize(QSize(16, 16))

        self.badge = QLabel("0", self)
        self.badge.setObjectName("filterCountBadge")
        self.badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.badge.setAttribute(
            Qt.WidgetAttribute.WA_TransparentForMouseEvents, True
        )
        self._count = 0
        self.refresh_theme()
        self.set_count(0)

    def refresh_theme(self) -> None:
        tokens = theme_tokens()
        self.setIcon(svg_icon("filter", color=tokens["text"], size=16))

    def set_count(self, count: int) -> None:
        self._count = max(0, int(count))
        self.badge.setText(str(self._count))
        has_badge = self._count > 0
        self.badge.setVisible(has_badge)
        self.setProperty("hasBadge", has_badge)
        style = self.style()
        if style is not None:
            style.unpolish(self)
            style.polish(self)
        self.badge.adjustSize()
        self._fit_minimum_width()
        self._place_badge()

    def resizeEvent(self, event) -> None:  # noqa: N802 (Qt naming)
        super().resizeEvent(event)
        self._place_badge()

    def showEvent(self, event) -> None:  # noqa: N802 (Qt naming)
        super().showEvent(event)
        self._place_badge()

    def _fit_minimum_width(self) -> None:
        text_width = self.fontMetrics().horizontalAdvance("Filter") + 22
        if self._count > 0:
            badge_width = max(18, self.badge.sizeHint().width() + 4)
            self.badge.setFixedWidth(badge_width)
            self.setMinimumWidth(text_width + badge_width + 44)
        else:
            self.setMinimumWidth(text_width + 28)

    def _place_badge(self) -> None:
        if not hasattr(self, "badge") or not self.badge.isVisible():
            return
        badge_width = max(18, self.badge.width())
        x = max(8, self.width() - badge_width - 10)
        y = max(0, (self.height() - self.badge.height()) // 2)
        self.badge.move(x, y)


class DatasetChip(QWidget):
    """Clickable dataset identity chip used by the top bar."""

    clicked = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("datasetChip")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip("Buka halaman Dataset")

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 6, 12, 6)
        layout.setSpacing(10)

        self._icon_label = QLabel(self)
        self._icon_label.setFixedSize(20, 20)
        self._icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.refresh_theme()
        layout.addWidget(self._icon_label)

        text_layout = QVBoxLayout()
        text_layout.setContentsMargins(0, 0, 0, 0)
        text_layout.setSpacing(2)

        self.name_label = ElidedLabel("Belum ada dataset", self)
        self.name_label.setObjectName("datasetChipName")
        self.name_label.setSizePolicy(
            QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred
        )
        self.name_label.setMinimumWidth(0)
        text_layout.addWidget(self.name_label)

        self.counts_label = ElidedLabel("0 case \u00b7 0 event", self)
        self.counts_label.setObjectName("datasetChipCounts")
        self.counts_label.setSizePolicy(
            QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred
        )
        text_layout.addWidget(self.counts_label)

        layout.addLayout(text_layout, 1)

    def refresh_theme(self) -> None:
        tokens = theme_tokens()
        self._icon_label.setPixmap(
            svg_icon("database", color=tokens["primary"], size=18).pixmap(18, 18)
        )

    def set_dataset_name(self, name: str) -> None:
        self.name_label.setText(name)
        self.name_label.setToolTip(name)

    def set_counts(self, text: str) -> None:
        self.counts_label.setText(text)
        self.counts_label.setToolTip(text)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802 (Qt naming)
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
        super().mouseReleaseEvent(event)


class TopBar(QWidget):
    """Application top bar: dataset identity, filter drawer and theme switch."""

    dataset_clicked = Signal()
    filter_clicked = Signal()
    theme_toggled = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("topBar")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setMinimumHeight(72)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(20, 8, 20, 8)
        layout.setSpacing(12)

        self.dataset_chip = DatasetChip(self)
        self.dataset_chip.setMinimumWidth(220)
        self.dataset_chip.clicked.connect(self._open_dataset)
        layout.addWidget(self.dataset_chip, 1)

        self.filter_button = BadgedFilterButton(self)
        self.filter_button.set_count(0)
        self.filter_button.clicked.connect(self.filter_clicked)
        layout.addWidget(self.filter_button)

        self.theme_button = QPushButton("", self)
        self.theme_button.setObjectName("themeToggle")
        self.theme_button.setIconSize(QSize(18, 18))
        self.theme_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.theme_button.clicked.connect(self.theme_toggled)
        self.set_theme_name(current_theme())
        layout.addWidget(self.theme_button)

    def _open_dataset(self) -> None:
        self.dataset_clicked.emit()

    def set_filter_count(self, count: int) -> None:
        self.filter_button.set_count(count)

    def set_theme_name(self, theme: str) -> None:
        tokens = theme_tokens(theme)
        self.dataset_chip.refresh_theme()
        self.filter_button.refresh_theme()
        if theme == "dark":
            self.theme_button.setIcon(svg_icon("sun", color=tokens["text"], size=18))
            self.theme_button.setToolTip("Ganti ke tema terang")
        else:
            self.theme_button.setIcon(svg_icon("moon", color=tokens["text"], size=18))
            self.theme_button.setToolTip("Ganti ke tema gelap")
