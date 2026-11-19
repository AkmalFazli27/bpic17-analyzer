from __future__ import annotations

from PySide6.QtWidgets import QLabel, QMainWindow


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("BPIC17 Analyzer")
        self.resize(1200, 800)
        self.setCentralWidget(
            QLabel("BPIC17 Analyzer - scaffold siap. Mulai dari plan anggota.")
        )
