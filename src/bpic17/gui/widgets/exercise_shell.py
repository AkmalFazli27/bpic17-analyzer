from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from bpic17.gui.widgets.page_header import PageHeader
from bpic17.gui.widgets.scroll_page import use_scroll_page
from bpic17.gui.widgets.section_card import SectionCard


class ExerciseShell(QWidget):
    """Shared page scaffold: description, parameters, run action and results."""

    def __init__(
        self,
        title: str,
        subtitle: str,
        description: str,
        parameters: str,
        *,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        layout = use_scroll_page(self, content_min_height=780)

        self.header = PageHeader(title, subtitle, self)
        self.run_button = QPushButton("Jalankan Analisis", self)
        self.run_button.setProperty("variant", "primary")
        self.run_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.run_button.setToolTip("Jalankan analisis pada log aktif")
        self.header.add_action(self.run_button)
        layout.addWidget(self.header)

        description_card = SectionCard("Deskripsi soal", "", self)
        description_label = QLabel(description, description_card)
        description_label.setObjectName("mutedText")
        description_label.setWordWrap(True)
        description_card.add_widget(description_label)
        layout.addWidget(description_card)

        parameter_card = SectionCard("Parameter", "", self)
        parameter_label = QLabel(parameters, parameter_card)
        parameter_label.setObjectName("mutedText")
        parameter_label.setWordWrap(True)
        parameter_card.add_widget(parameter_label)
        layout.addWidget(parameter_card)

        status_row = QHBoxLayout()
        status_row.setContentsMargins(0, 0, 0, 0)
        status_row.setSpacing(8)
        self.status_label = QLabel("Belum ada dataset yang dimuat.", self)
        self.status_label.setObjectName("mutedText")
        self.status_label.setWordWrap(True)
        status_row.addWidget(self.status_label, 1)
        layout.addLayout(status_row)

        self.progress_bar = QProgressBar(self)
        self.progress_bar.setRange(0, 0)
        self.progress_bar.setVisible(False)
        self.progress_bar.setFixedHeight(6)
        layout.addWidget(self.progress_bar)

        self.results_container = QWidget(self)
        self.results_container.setMinimumHeight(340)
        self.results_layout = QVBoxLayout(self.results_container)
        self.results_layout.setContentsMargins(0, 0, 0, 0)
        self.results_layout.setSpacing(12)
        layout.addWidget(self.results_container, 1)

    def add_result(self, widget: QWidget, stretch: int = 1) -> None:
        self.results_layout.addWidget(widget, stretch)

    def set_status(self, text: str, level: str = "") -> None:
        self.status_label.setText(text)
        self.status_label.setProperty("role", level)
        style = self.status_label.style()
        if style is not None:
            style.unpolish(self.status_label)
            style.polish(self.status_label)

    def set_running(self, running: bool, has_dataset: bool) -> None:
        self.run_button.setEnabled((not running) and has_dataset)
        self.progress_bar.setVisible(running)
