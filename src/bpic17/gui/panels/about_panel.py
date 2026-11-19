from __future__ import annotations

from PySide6.QtWidgets import QLabel, QWidget


class AboutPanel(QWidget):
    def __init__(self) -> None:
        super().__init__()
        QLabel("AboutPanel - stub panel.", self)
