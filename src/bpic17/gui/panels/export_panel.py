from __future__ import annotations

from PySide6.QtWidgets import QLabel, QWidget


class ExportPanel(QWidget):
    def __init__(self) -> None:
        super().__init__()
        QLabel("ExportPanel - stub panel.", self)
