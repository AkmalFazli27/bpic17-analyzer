from __future__ import annotations

from PySide6.QtWidgets import QLabel, QWidget


class CaseTable(QWidget):
    def __init__(self) -> None:
        super().__init__()
        QLabel("CaseTable - daftar case dan pencarian ID.", self)
