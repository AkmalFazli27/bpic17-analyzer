from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QLabel, QPushButton, QSizePolicy, QVBoxLayout, QWidget


class EmptyState(QWidget):
    """Friendly placeholder with icon, explanation and a direct action."""

    action_clicked = Signal()

    def __init__(
        self,
        icon: str = "▤",
        title: str = "Belum ada data",
        description: str = "",
        action_text: str = "",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("emptyState")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Maximum
        )
        self.setMinimumHeight(230)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 26, 28, 26)
        layout.setSpacing(10)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.icon_label = QLabel(icon, self)
        self.icon_label.setObjectName("emptyStateIcon")
        self.icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.icon_label)

        self.title_label = QLabel(title, self)
        self.title_label.setObjectName("emptyStateTitle")
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.title_label.setWordWrap(True)
        layout.addWidget(self.title_label)

        self.description_label = QLabel(description, self)
        self.description_label.setObjectName("emptyStateDesc")
        self.description_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.description_label.setWordWrap(True)
        self.description_label.setMaximumWidth(580)
        self.description_label.setSizePolicy(
            QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Minimum
        )
        layout.addWidget(self.description_label)

        self.action_button: QPushButton | None = None
        if action_text:
            layout.addSpacing(6)
            self.action_button = QPushButton(action_text, self)
            self.action_button.setProperty("variant", "primary")
            self.action_button.setCursor(Qt.CursorShape.PointingHandCursor)
            self.action_button.clicked.connect(self.action_clicked)
            layout.addWidget(
                self.action_button,
                0,
                Qt.AlignmentFlag.AlignHCenter,
            )

    def set_texts(self, icon: str, title: str, description: str) -> None:
        self.icon_label.setText(icon)
        self.title_label.setText(title)
        self.description_label.setText(description)

    def set_action_text(self, text: str) -> None:
        if self.action_button is not None:
            self.action_button.setText(text)
