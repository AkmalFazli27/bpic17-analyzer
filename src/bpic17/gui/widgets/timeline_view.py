from __future__ import annotations

from PySide6.QtWidgets import QLabel, QWidget


class TimelineView(QWidget):
    def __init__(self) -> None:
        super().__init__()
        QLabel("TimelineView - urutan event satu case.", self)
