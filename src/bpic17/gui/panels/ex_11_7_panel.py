from __future__ import annotations

from PySide6.QtWidgets import QLabel, QWidget


class Ex117Panel(QWidget):
    def __init__(self) -> None:
        super().__init__()
        QLabel("Ex117Panel - stub panel.", self)
