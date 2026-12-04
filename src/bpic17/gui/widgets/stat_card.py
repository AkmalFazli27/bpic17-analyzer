from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget


class StatCard(QWidget):
    """A compact KPI card with an optional icon and supporting caption."""

    def __init__(
        self,
        label: str,
        value: str = "-",
        *,
        icon: str = "",
        subtitle: str = "",
        compact: bool = False,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("statCard")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(4)

        top_row = QHBoxLayout()
        top_row.setContentsMargins(0, 0, 0, 0)
        top_row.setSpacing(6)

        self.icon_label = QLabel(icon, self)
        self.icon_label.setObjectName("statIcon")
        self.icon_label.setVisible(bool(icon))
        top_row.addWidget(self.icon_label)

        self.label_label = QLabel(label, self)
        self.label_label.setObjectName("statLabel")
        top_row.addWidget(self.label_label)
        top_row.addStretch(1)
        layout.addLayout(top_row)

        self.value_label = QLabel(value, self)
        self.value_label.setObjectName("statValue")
        self.value_label.setProperty("statValue", True)
        self.value_label.setWordWrap(True)
        if compact:
            self.value_label.setProperty("compact", True)
        layout.addWidget(self.value_label)

        self.subtitle_label = QLabel(subtitle, self)
        self.subtitle_label.setObjectName("statSub")
        self.subtitle_label.setWordWrap(True)
        self.subtitle_label.setVisible(bool(subtitle))
        layout.addWidget(self.subtitle_label)

    def set_value(self, value: str) -> None:
        self.value_label.setText(value)

    def set_label(self, label: str) -> None:
        self.label_label.setText(label)

    def set_subtitle(self, subtitle: str) -> None:
        self.subtitle_label.setText(subtitle)
        self.subtitle_label.setVisible(bool(subtitle))

    def set_icon(self, icon: str) -> None:
        self.icon_label.setText(icon)
        self.icon_label.setVisible(bool(icon))

    def set_accent(self, accent: bool) -> None:
        self.setProperty("accent", bool(accent))
        style = self.style()
        if style is not None:
            style.unpolish(self)
            style.polish(self)
