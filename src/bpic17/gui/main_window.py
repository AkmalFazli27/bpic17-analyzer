from __future__ import annotations

from pathlib import Path

from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QListWidget,
    QMainWindow,
    QStackedWidget,
    QWidget,
)

from bpic17.gui.panels.about_panel import AboutPanel
from bpic17.gui.panels.dataset_panel import DatasetPanel
from bpic17.gui.panels.ex_11_15_panel import Ex1115Panel
from bpic17.gui.panels.ex_11_18_panel import Ex1118Panel
from bpic17.gui.panels.ex_11_22_panel import Ex1122Panel
from bpic17.gui.panels.ex_11_7_panel import Ex117Panel
from bpic17.gui.panels.explorer_panel import ExplorerPanel
from bpic17.gui.panels.export_panel import ExportPanel
from bpic17.gui.panels.overview_panel import OverviewPanel
from bpic17.gui.state import AppState, DatasetStatus
from bpic17.gui.workers import WorkerRunner

PAGE_SPECS: tuple[tuple[str, type[QWidget]], ...] = (
    ("Dataset", DatasetPanel),
    ("Overview", OverviewPanel),
    ("Exercise 11.7", Ex117Panel),
    ("Exercise 11.15", Ex1115Panel),
    ("Exercise 11.18", Ex1118Panel),
    ("Exercise 11.22", Ex1122Panel),
    ("Explorer", ExplorerPanel),
    ("Export", ExportPanel),
    ("About", AboutPanel),
)


class MainWindow(QMainWindow):
    def __init__(
        self,
        state: AppState | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("BPIC17 Analyzer")
        self.resize(1200, 800)

        self.state = state if state is not None else AppState(self)
        self.worker_runner = WorkerRunner(self)
        self._thread_pool = self.worker_runner.pool

        self.pages: dict[str, QWidget] = {}
        self._build_ui()
        self._build_menu()
        self._build_status_bar()

        self.state.dataset_changed.connect(self._refresh_dataset_status)
        self._refresh_dataset_status()

    @property
    def last_warnings(self) -> list[str]:
        return self.dataset_panel.last_warnings

    @property
    def last_error(self) -> str:
        return self.dataset_panel.last_error

    def _build_ui(self) -> None:
        container = QWidget(self)
        layout = QHBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.navigation_list = QListWidget(container)
        self.navigation_list.setObjectName("navigationList")
        self.navigation_list.setFixedWidth(190)

        self.page_stack = QStackedWidget(container)
        self.page_stack.setObjectName("pageStack")

        self.dataset_panel = DatasetPanel(
            self.state,
            self.worker_runner,
        )
        self.overview_panel = OverviewPanel(
            self.state,
            self.worker_runner,
        )
        self.ex_11_7_panel = Ex117Panel(
            self.state,
            self.worker_runner,
        )
        self.ex_11_15_panel = Ex1115Panel(
            self.state,
            self.worker_runner,
        )
        self.ex_11_18_panel = Ex1118Panel(
            self.state,
            self.worker_runner,
        )
        self.ex_11_22_panel = Ex1122Panel(
            self.state,
            self.worker_runner,
        )
        self.explorer_panel = ExplorerPanel(
            self.state,
            self.worker_runner,
        )
        self.export_panel = ExportPanel(
            self.state,
            self.worker_runner,
        )
        self.about_panel = AboutPanel()
        prepared_pages: dict[str, QWidget] = {
            "Dataset": self.dataset_panel,
            "Overview": self.overview_panel,
            "Exercise 11.7": self.ex_11_7_panel,
            "Exercise 11.15": self.ex_11_15_panel,
            "Exercise 11.18": self.ex_11_18_panel,
            "Exercise 11.22": self.ex_11_22_panel,
            "Explorer": self.explorer_panel,
            "Export": self.export_panel,
            "About": self.about_panel,
        }

        for label, panel_type in PAGE_SPECS:
            page = prepared_pages.get(label)
            if page is None:
                page = panel_type()
            self.navigation_list.addItem(label)
            self.page_stack.addWidget(page)
            self.pages[label] = page

        layout.addWidget(self.navigation_list)
        layout.addWidget(self.page_stack, 1)
        self.setCentralWidget(container)

        self.navigation_list.currentRowChanged.connect(
            self._on_navigation_changed
        )
        self.navigation_list.setCurrentRow(0)

    def _build_menu(self) -> None:
        self.file_menu = self.menuBar().addMenu("&File")

        self.open_action = QAction("&Open...", self)
        self.open_action.setShortcut(QKeySequence.StandardKey.Open)
        self.open_action.setStatusTip("Impor file XES")
        self.open_action.triggered.connect(self.open_dataset_dialog)
        self.file_menu.addAction(self.open_action)

        self.file_menu.addSeparator()

        self.exit_action = QAction("E&xit", self)
        self.exit_action.setShortcut(QKeySequence.StandardKey.Quit)
        self.exit_action.setStatusTip("Keluar dari aplikasi")
        self.exit_action.triggered.connect(self.close)
        self.file_menu.addAction(self.exit_action)

    def _build_status_bar(self) -> None:
        status_bar = self.statusBar()
        self.status_message_label = QLabel("Siap.", self)
        self.dataset_label = QLabel("Dataset: -", self)
        self.counts_label = QLabel("0 case / 0 event", self)
        status_bar.addWidget(self.status_message_label, 1)
        status_bar.addPermanentWidget(self.dataset_label)
        status_bar.addPermanentWidget(self.counts_label)

    def _on_navigation_changed(self, row: int) -> None:
        if row >= 0:
            self.page_stack.setCurrentIndex(row)

    def _refresh_dataset_status(self) -> None:
        info = self.state.log_info
        if info is None:
            self.dataset_label.setText("Dataset: -")
            self.counts_label.setText("0 case / 0 event")
        else:
            self.dataset_label.setText(f"Dataset: {info.file_name}")
            self.counts_label.setText(
                f"{info.n_cases:,} case / {info.n_events:,} event"
            )

        self.status_message_label.setText(self.state.dataset_message)
        self.open_action.setEnabled(
            self.state.dataset_status is not DatasetStatus.LOADING
        )

    def open_dataset_dialog(self) -> None:
        self.dataset_panel.open_file_dialog()

    def load_dataset(self, path: str | Path) -> None:
        self.dataset_panel.load_dataset(path)
