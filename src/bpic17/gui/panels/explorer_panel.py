from __future__ import annotations

from PySide6.QtWidgets import QLabel, QWidget


class ExplorerPanel(QWidget):
    def __init__(self) -> None:
        super().__init__()
        QLabel("ExplorerPanel - stub panel.", self)
