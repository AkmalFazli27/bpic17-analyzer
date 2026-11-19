from __future__ import annotations

from PySide6.QtWidgets import QLabel, QWidget


class Ex1118Panel(QWidget):
    def __init__(self) -> None:
        super().__init__()
        QLabel("Ex1118Panel - stub panel.", self)
