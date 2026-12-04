from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

_ICONS = {
    "info": "i",
    "success": "✓",
    "warning": "!",
    "danger": "×",
}


def _repolish(widget: QWidget) -> None:
    style = widget.style()
    if style is not None:
        style.unpolish(widget)
        style.polish(widget)


class InfoBanner(QWidget):
    """Inline info/status banner with optional expandable technical detail."""

    def __init__(
        self,
        level: str = "info",
        message: str = "",
        details: str = "",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("infoBanner")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setProperty("level", level)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 9, 12, 9)
        layout.setSpacing(6)

        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(8)

        self.icon_label = QLabel(_ICONS.get(level, "i"), self)
        self.icon_label.setObjectName("bannerIcon")
        row.addWidget(self.icon_label)

        self.message_label = QLabel(message, self)
        self.message_label.setObjectName("bannerMessage")
        self.message_label.setWordWrap(True)
        row.addWidget(self.message_label, 1)

        self.toggle_button = QToolButton(self)
        self.toggle_button.setObjectName("bannerToggle")
        self.toggle_button.setText("Detail")
        self.toggle_button.setCheckable(True)
        self.toggle_button.setToolTip("Tampilkan detail teknis")
        self.toggle_button.setVisible(bool(details))
        self.toggle_button.toggled.connect(self._on_toggle)
        row.addWidget(self.toggle_button)
        layout.addLayout(row)

        self.detail_edit = QPlainTextEdit(self)
        self.detail_edit.setObjectName("bannerDetail")
        self.detail_edit.setReadOnly(True)
        self.detail_edit.setMaximumHeight(90)
        self.detail_edit.setVisible(False)
        layout.addWidget(self.detail_edit)

        self._details = details
        if details:
            self.detail_edit.setPlainText(details)

        self.setVisible(bool(message))

    def _on_toggle(self, checked: bool) -> None:
        self.detail_edit.setVisible(checked and bool(self._details))
        self.toggle_button.setText("Sembunyikan" if checked else "Detail")

    def set_level(self, level: str) -> None:
        self.setProperty("level", level)
        self.icon_label.setText(_ICONS.get(level, "i"))
        _repolish(self)

    def set_message(self, message: str, details: str = "") -> None:
        self._details = details
        self.message_label.setText(message)
        self.detail_edit.setPlainText(details)
        self.toggle_button.setVisible(bool(details))
        self.toggle_button.setChecked(False)
        self.detail_edit.setVisible(False)
        self.toggle_button.setText("Detail")
        self.setVisible(bool(message))

    def clear(self) -> None:
        self._details = ""
        self.message_label.clear()
        self.detail_edit.clear()
        self.detail_edit.setVisible(False)
        self.toggle_button.setVisible(False)
        self.setVisible(False)
