from __future__ import annotations

from pathlib import Path

import pm4py as _pm4py  # noqa: F401 - muat cvxopt/BLAS sebelum DLL Qt pada Windows
from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import (
    QAction,
    QColor,
    QFont,
    QIcon,
    QKeySequence,
    QPainter,
    QPixmap,
)
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from bpic17.gui.panels.about_panel import AboutPanel
from bpic17.gui.panels.dataset_panel import DatasetPanel
from bpic17.gui.panels.discovery_panel import DiscoveryPanel
from bpic17.gui.panels.ex_11_15_panel import Ex1115Panel
from bpic17.gui.panels.ex_11_18_panel import Ex1118Panel
from bpic17.gui.panels.ex_11_22_panel import Ex1122Panel
from bpic17.gui.panels.ex_11_7_panel import Ex117Panel
from bpic17.gui.panels.explorer_panel import ExplorerPanel
from bpic17.gui.panels.export_panel import ExportPanel
from bpic17.gui.panels.filter_panel import FilterPanel
from bpic17.gui.panels.overview_panel import OverviewPanel
from bpic17.gui.panels.variants_panel import VariantsPanel
from bpic17.gui.state import AppState, DatasetStatus
from bpic17.gui.style import APP_NAME, APP_TAGLINE, current_theme, set_theme, theme_tokens
from bpic17.gui.widgets.filter_drawer import FilterDrawer
from bpic17.gui.widgets.icons import svg_icon
from bpic17.gui.widgets.top_bar import TopBar
from bpic17.gui.workers import WorkerRunner
from bpic17 import config

# (group title, ((page label, svg icon name, panel class, tooltip), ...))
NAV_GROUPS: tuple[tuple[str, tuple[tuple[str, str, type[QWidget] | None, str], ...]], ...] = (
    (
        "DATA",
        (
            ("Dataset", "database", DatasetPanel, "Impor dan periksa event log XES"),
        ),
    ),
    (
        "ANALISIS",
        (
            ("Statistik", "bar_chart", OverviewPanel, "Ringkasan metrik dan grafik proses"),
            ("Case", "cases", ExplorerPanel, "Telusuri case dan trace event"),
            ("Varian", "variants", VariantsPanel, "Pola urutan aktivitas dan frekuensinya"),
            (
                "Process Discovery",
                "process_map",
                DiscoveryPanel,
                "Process Discovery (Alpha & Inductive), Petri net, soundness, dan metrik kualitas",
            ),
        ),
    ),
    (
        "STUDI KASUS BPIC17",
        (
            (
                "Exercise 11.7",
                "ex_11_7",
                Ex117Panel,
                "Total case, cycle time, accepted, refused, cancelled",
            ),
            (
                "Exercise 11.15",
                "ex_11_15",
                Ex1115Panel,
                "Minimal dua complete W_Assess Potential Fraud",
            ),
            (
                "Exercise 11.18",
                "ex_11_18",
                Ex1118Panel,
                "Dua complete oleh resource yang sama",
            ),
            (
                "Exercise 11.22",
                "ex_11_22",
                Ex1122Panel,
                "O_Cancelled kemudian diikuti O_Accepted",
            ),
        ),
    ),
    (
        "LAINNYA",
        (
            ("Export", "export", ExportPanel, "Ekspor hasil analisis ke CSV"),
            ("About", "info", AboutPanel, "Informasi aplikasi dan lingkungan"),
        ),
    ),
)

SIDEBAR_WIDTH = 232


class _SidebarHeader(QWidget):
    """App identity block at the top of the sidebar."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("sidebarHeader")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setFixedHeight(68)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 12, 12, 10)
        layout.setSpacing(2)

        name_label = QLabel(APP_NAME, self)
        name_label.setObjectName("sidebarAppName")

        sub_label = QLabel(APP_TAGLINE, self)
        sub_label.setObjectName("sidebarAppTagline")

        layout.addWidget(name_label)
        layout.addWidget(sub_label)


class _SidebarContainer(QWidget):
    """Full sidebar: identity header, grouped navigation list."""

    def __init__(self, nav_list: QListWidget, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("sidebar")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setFixedWidth(SIDEBAR_WIDTH)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self._header = _SidebarHeader(self)
        layout.addWidget(self._header)

        divider = QWidget(self)
        divider.setObjectName("sidebarDivider")
        divider.setFixedHeight(1)
        layout.addWidget(divider)

        layout.addWidget(nav_list, 1)


class MainWindow(QMainWindow):
    def __init__(
        self,
        state: AppState | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(APP_NAME)
        self.resize(1200, 800)
        self.setMinimumSize(1024, 600)

        self.state = state if state is not None else AppState(self)
        self.worker_runner = WorkerRunner(self)
        self._thread_pool = self.worker_runner.pool

        self.pages: dict[str, QWidget] = {}
        self._nav_index_by_label: dict[str, int] = {}
        self._build_ui()
        self._build_menu()
        self._build_status_bar()

        self.state.dataset_changed.connect(self._refresh_dataset_status)
        self.state.filters_changed.connect(self._refresh_filter_badge)
        self._refresh_dataset_status()
        self._refresh_filter_badge()
        self.show_page("Dataset")

    @property
    def last_warnings(self) -> list[str]:
        return self.dataset_panel.last_warnings

    @property
    def last_error(self) -> str:
        return self.dataset_panel.last_error

    def _build_ui(self) -> None:
        container = QWidget(self)
        container.setObjectName("contentArea")
        root_layout = QHBoxLayout(container)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        self.navigation_list = QListWidget()
        self.navigation_list.setObjectName("navigationList")
        self.navigation_list.setFixedWidth(SIDEBAR_WIDTH)
        self.navigation_list.setFrameShape(QListWidget.Shape.NoFrame)
        self.navigation_list.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        self.navigation_list.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded
        )
        self.navigation_list.setSpacing(0)
        self.navigation_list.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )
        self.navigation_list.setIconSize(QSize(18, 18))

        self.page_stack = QStackedWidget(container)
        self.page_stack.setObjectName("pageStack")

        self.dataset_panel = DatasetPanel(self.state, self.worker_runner)
        self.overview_panel = OverviewPanel(self.state, self.worker_runner)
        self.ex_11_7_panel = Ex117Panel(self.state, self.worker_runner)
        self.ex_11_15_panel = Ex1115Panel(self.state, self.worker_runner)
        self.ex_11_18_panel = Ex1118Panel(self.state, self.worker_runner)
        self.ex_11_22_panel = Ex1122Panel(self.state, self.worker_runner)
        self.explorer_panel = ExplorerPanel(self.state, self.worker_runner)
        self.variants_panel = VariantsPanel(self.state, self.worker_runner)
        self.discovery_panel = DiscoveryPanel(self.state, self.worker_runner)
        self.export_panel = ExportPanel(self.state, self.worker_runner)
        self.filter_panel = FilterPanel(self.state, self.worker_runner)
        self.about_panel = AboutPanel()

        prepared_pages: dict[str, QWidget] = {
            "Dataset": self.dataset_panel,
            "Statistik": self.overview_panel,
            "Case": self.explorer_panel,
            "Varian": self.variants_panel,
            "Process Discovery": self.discovery_panel,
            "Exercise 11.7": self.ex_11_7_panel,
            "Exercise 11.15": self.ex_11_15_panel,
            "Exercise 11.18": self.ex_11_18_panel,
            "Exercise 11.22": self.ex_11_22_panel,
            "Export": self.export_panel,
            "Filter": self.filter_panel,
            "About": self.about_panel,
        }
        self._nav_icon_items: list[tuple[QListWidgetItem, str]] = []

        for group_title, entries in NAV_GROUPS:
            header = QListWidgetItem(group_title)
            header.setFlags(Qt.ItemFlag.NoItemFlags)
            header.setForeground(QColor("#93C5FD"))
            header_font = QFont(self.navigation_list.font())
            header_font.setPointSizeF(7.5)
            header_font.setBold(True)
            header_font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1.0)
            header.setFont(header_font)
            header.setSizeHint(QSize(0, 38))
            self.navigation_list.addItem(header)

            for label, icon, panel_type, tooltip in entries:
                if panel_type is None:
                    item = QListWidgetItem(f"{label}   \u00b7   Segera")
                    item.setIcon(self._nav_icon(icon))
                    item.setFlags(Qt.ItemFlag.NoItemFlags)
                    item.setToolTip("Segera hadir")
                    item.setSizeHint(QSize(0, 36))
                    self.navigation_list.addItem(item)
                    self._nav_icon_items.append((item, icon))
                    continue

                page = prepared_pages.get(label)
                if page is None:
                    page = panel_type()
                item = QListWidgetItem(label)
                item.setIcon(self._nav_icon(icon))
                item.setData(Qt.ItemDataRole.UserRole, label)
                item.setToolTip(tooltip)
                item.setSizeHint(QSize(0, 36))
                self.navigation_list.addItem(item)
                self._nav_icon_items.append((item, icon))
                self.page_stack.addWidget(page)
                self.pages[label] = page
                self._nav_index_by_label[label] = self.navigation_list.count() - 1

        # FilterPanel lives in page_stack and is opened via FilterDrawer -> "Kelola di halaman Filter"
        self.page_stack.addWidget(self.filter_panel)
        self.pages["Filter"] = self.filter_panel

        self.overview_panel.dataset_requested.connect(
            lambda: self.show_page("Dataset")
        )
        self.filter_panel.dataset_requested.connect(
            lambda: self.show_page("Dataset")
        )
        self.explorer_panel.dataset_requested.connect(
            lambda: self.show_page("Dataset")
        )
        self.variants_panel.dataset_requested.connect(
            lambda: self.show_page("Dataset")
        )
        self.discovery_panel.dataset_requested.connect(
            lambda: self.show_page("Dataset")
        )
        self.discovery_panel.filter_requested.connect(
            lambda: self.show_page("Filter")
        )
        self.export_panel.exercise_requested.connect(
            lambda: self.show_page("Exercise 11.7")
        )

        sidebar = _SidebarContainer(self.navigation_list, container)

        right_container = QWidget(container)
        right_container.setObjectName("rightContainer")
        right_layout = QVBoxLayout(right_container)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(0)

        self.top_bar = TopBar(right_container)
        self.top_bar.dataset_clicked.connect(lambda: self.show_page("Dataset"))
        self.top_bar.filter_clicked.connect(self._toggle_filter_drawer)
        self.top_bar.theme_toggled.connect(self._toggle_theme)
        right_layout.addWidget(self.top_bar)
        right_layout.addWidget(self.page_stack, 1)

        root_layout.addWidget(sidebar)
        root_layout.addWidget(right_container, 1)
        self.setCentralWidget(container)

        self.dataset_label = self.top_bar.dataset_chip.name_label

        self.filter_drawer = FilterDrawer(right_container)
        self.filter_drawer.manage_requested.connect(self._open_filter_page)
        self.filter_drawer.reset_requested.connect(self._reset_filters_from_drawer)
        self.filter_drawer.raise_()

        self.navigation_list.currentRowChanged.connect(self._on_navigation_changed)

    def _nav_icon(self, icon_name: str) -> QIcon:
        tokens = theme_tokens()
        return svg_icon(
            icon_name,
            color=tokens["sidebar_text"],
            size=18,
            stroke_width=1.5,
        )

    def _build_menu(self) -> None:
        self.file_menu = self.menuBar().addMenu("&File")

        self.open_action = QAction("&Buka...", self)
        self.open_action.setShortcut(QKeySequence.StandardKey.Open)
        self.open_action.setStatusTip("Impor file XES")
        self.open_action.setToolTip("Impor file XES (Ctrl+O)")
        self.open_action.triggered.connect(self.open_dataset_dialog)
        self.file_menu.addAction(self.open_action)

        self.file_menu.addSeparator()

        self.exit_action = QAction("&Keluar", self)
        self.exit_action.setShortcut(QKeySequence.StandardKey.Quit)
        self.exit_action.setStatusTip("Keluar dari aplikasi")
        self.exit_action.setToolTip("Keluar dari aplikasi (Ctrl+Q)")
        self.exit_action.triggered.connect(self.close)
        self.file_menu.addAction(self.exit_action)

        self.view_menu = self.menuBar().addMenu("&Tampilan")
        self.fullscreen_action = QAction("Layar Penuh", self)
        self.fullscreen_action.setShortcut(QKeySequence("F11"))
        self.fullscreen_action.setCheckable(True)
        self.fullscreen_action.setStatusTip("Aktifkan atau keluar dari layar penuh")
        self.fullscreen_action.setToolTip("Layar penuh (F11)")
        self.fullscreen_action.toggled.connect(self._toggle_fullscreen)
        self.view_menu.addAction(self.fullscreen_action)
        self.view_menu.addSeparator()

        self.page_actions: dict[str, QAction] = {}
        shortcut_number = 1
        for _group, entries in NAV_GROUPS:
            for label, _icon, panel_type, _tooltip in entries:
                action = QAction(label, self)
                if panel_type is None:
                    action.setEnabled(False)
                    action.setText(f"{label} (Segera)")
                    action.setStatusTip("Segera hadir")
                    action.setToolTip("Segera hadir")
                    self.view_menu.addAction(action)
                    continue
                if shortcut_number <= 9:
                    action.setShortcut(QKeySequence(f"Ctrl+{shortcut_number}"))
                elif shortcut_number == 10:
                    action.setShortcut(QKeySequence("Ctrl+0"))
                shortcut_number += 1
                action.setStatusTip(f"Buka halaman {label}")
                action.setToolTip(f"Buka halaman {label}")
                action.triggered.connect(
                    lambda _checked=False, target=label: self.show_page(target)
                )
                self.view_menu.addAction(action)
                self.page_actions[label] = action

        self.help_menu = self.menuBar().addMenu("&Bantuan")
        self.about_action = QAction("Tentang Aplikasi", self)
        self.about_action.setStatusTip("Informasi aplikasi")
        self.about_action.setToolTip("Tentang aplikasi")
        self.about_action.triggered.connect(lambda: self.show_page("About"))
        self.help_menu.addAction(self.about_action)

    def _build_status_bar(self) -> None:
        status_bar = self.statusBar()
        status_bar.setSizeGripEnabled(False)

        self.status_message_label = QLabel("Siap.", self)
        self.counts_label = QLabel("0 case \u00b7 0 event", self)
        self.counts_label.setObjectName("statusCounts")
        self.filter_badge = QPushButton("Tanpa filter", self)
        self.filter_badge.setObjectName("filterBadge")
        self.filter_badge.setCursor(Qt.CursorShape.PointingHandCursor)
        self.filter_badge.setToolTip("Buka halaman Filter")
        self.filter_badge.clicked.connect(lambda: self.show_page("Filter"))

        status_bar.addWidget(self.status_message_label, 1)
        status_bar.addPermanentWidget(self.counts_label)
        status_bar.addPermanentWidget(self.filter_badge)

    def _toggle_fullscreen(self, enabled: bool) -> None:
        if enabled:
            self.showFullScreen()
        else:
            self.showNormal()

    def _toggle_filter_drawer(self) -> None:
        if self.filter_drawer.is_open():
            self.filter_drawer.hide_drawer()
        else:
            self.filter_drawer.show_drawer()

    def _open_filter_page(self) -> None:
        self.show_page("Filter")
        self.filter_drawer.hide_drawer()

    def _reset_filters_from_drawer(self) -> None:
        self.filter_panel._on_reset_all_clicked()
        self.filter_drawer.hide_drawer()

    def _toggle_theme(self) -> None:
        app = QApplication.instance()
        if app is None:
            return
        theme = "dark" if current_theme() == "light" else "light"
        set_theme(app, theme)
        self.top_bar.set_theme_name(theme)
        for item, icon_name in getattr(self, "_nav_icon_items", []):
            item.setIcon(self._nav_icon(icon_name))
        refresh = getattr(self.overview_panel, "refresh_theme", None)
        if callable(refresh):
            refresh()
        self.update()

    def resizeEvent(self, event) -> None:  # noqa: N802 (Qt naming)
        super().resizeEvent(event)
        if hasattr(self, "filter_drawer"):
            self.filter_drawer.sync_geometry()

    def closeEvent(self, event) -> None:  # noqa: N802 (Qt naming)
        if hasattr(self, "worker_runner"):
            self.worker_runner.wait_for_done(2000)
        super().closeEvent(event)

    def show_page(self, label: str) -> None:
        """Navigate to a page by its public label."""
        if label == "Peta Proses" and "Process Discovery" in self.pages:
            label = "Process Discovery"
        if label not in self.pages:
            return
        if hasattr(self, "filter_drawer") and self.filter_drawer.is_open():
            self.filter_drawer.hide_drawer()
        if label not in self._nav_index_by_label:
            self.navigation_list.blockSignals(True)
            self.navigation_list.setCurrentRow(-1)
            self.navigation_list.clearSelection()
            self.navigation_list.blockSignals(False)
            self.page_stack.setCurrentWidget(self.pages[label])
            return
        row = self._nav_index_by_label[label]
        if self.navigation_list.currentRow() == row:
            self.page_stack.setCurrentWidget(self.pages[label])
            return
        self.navigation_list.setCurrentRow(row)

    def _on_navigation_changed(self, row: int) -> None:
        item = self.navigation_list.item(row)
        if item is None:
            return
        label = item.data(Qt.ItemDataRole.UserRole)
        if isinstance(label, str) and label in self.pages:
            self.page_stack.setCurrentWidget(self.pages[label])

    @staticmethod
    def _count_df(df) -> tuple[int, int]:
        if df is None or df.empty:
            return 0, 0
        events = len(df)
        if config.CASE_ID in df.columns:
            cases = int(df[config.CASE_ID].dropna().nunique())
        else:
            cases = 0
        return cases, events

    def _active_original_counts(self) -> tuple[int, int, int, int]:
        info = self.state.log_info
        raw_df = self.state.raw_df
        active_df = self.state.df
        if info is not None:
            original_cases, original_events = info.n_cases, info.n_events
        else:
            original_cases, original_events = self._count_df(raw_df)
        active_cases, active_events = self._count_df(active_df)
        return active_cases, active_events, original_cases, original_events

    def _format_log_counts(
        self,
        active_cases: int,
        active_events: int,
        original_cases: int,
        original_events: int,
    ) -> str:
        if original_cases == 0 and original_events == 0:
            return "0 case \u00b7 0 event"
        if self.state.is_filtered:
            return (
                f"{active_cases:,} dari {original_cases:,} case \u00b7 "
                f"{active_events:,} dari {original_events:,} event"
            )
        return f"{active_cases:,} case \u00b7 {active_events:,} event"

    def _refresh_counts(self) -> None:
        active_cases, active_events, original_cases, original_events = (
            self._active_original_counts()
        )
        text = self._format_log_counts(
            active_cases,
            active_events,
            original_cases,
            original_events,
        )
        self.counts_label.setText(text)
        self.top_bar.dataset_chip.set_counts(text)
        self.filter_drawer.set_context(
            self.state.log_info,
            active_cases,
            active_events,
            original_cases,
            original_events,
            [f.describe() for f in self.state.filter_engine.filters],
        )

    def _refresh_dataset_status(self) -> None:
        info = self.state.log_info
        file_name = info.file_name if info is not None else "Belum ada dataset"
        self.dataset_label.setText(file_name)
        self.dataset_label.setToolTip(file_name)
        self.top_bar.dataset_chip.set_dataset_name(file_name)
        self.top_bar.dataset_chip.setToolTip(
            "Buka halaman Dataset" if info is not None else "Belum ada dataset"
        )

        self.status_message_label.setText(self.state.dataset_message)
        self.open_action.setEnabled(
            self.state.dataset_status is not DatasetStatus.LOADING
        )
        self._refresh_filter_badge()

    def _refresh_filter_badge(self) -> None:
        count = len(self.state.filter_engine.filters)
        if count:
            text = f"Filter aktif: {count}"
            self.filter_badge.setProperty("active", True)
            self.filter_badge.setVisible(True)
            self.filter_badge.setToolTip(
                f"{count} filter aktif. Klik untuk membuka halaman Filter."
            )
            self.filter_badge.setText(text)
            minimum = max(96, self.filter_badge.fontMetrics().horizontalAdvance(text) + 24)
            self.filter_badge.setMinimumWidth(minimum)
            style = self.filter_badge.style()
            if style is not None:
                style.unpolish(self.filter_badge)
                style.polish(self.filter_badge)
        else:
            self.filter_badge.setProperty("active", False)
            self.filter_badge.setVisible(False)
            self.filter_badge.setToolTip("")
        self.top_bar.set_filter_count(count)
        self._refresh_counts()

    def open_dataset_dialog(self) -> None:
        self.dataset_panel.open_file_dialog()

    def load_dataset(self, path: str | Path) -> None:
        self.dataset_panel.load_dataset(path)
