from __future__ import annotations

from PySide6.QtWidgets import QLabel, QWidget


class Ex1122Panel(QWidget):
    def __init__(self) -> None:
        super().__init__()
        QLabel("Ex1122Panel - stub panel.", self)
