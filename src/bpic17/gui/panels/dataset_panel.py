from __future__ import annotations

from PySide6.QtWidgets import QLabel, QWidget


class DatasetPanel(QWidget):
    def __init__(self) -> None:
        super().__init__()
        QLabel("DatasetPanel - stub panel.", self)
