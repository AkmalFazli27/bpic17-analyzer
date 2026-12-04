from __future__ import annotations

from PySide6.QtCore import QEasingCurve, QPropertyAnimation, QRect, Qt, Signal
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from bpic17.gui.state import AppState
from bpic17.models import LogInfo


class FilterDrawer(QWidget):
    """Right-side quick drawer for the active filter pipeline."""

    manage_requested = Signal()
    reset_requested = Signal()
    closed = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("filterDrawer")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setFixedWidth(380)
        self.setVisible(False)
        self._open = False
        self._animation = QPropertyAnimation(self, b"geometry", self)
        self._animation.setDuration(180)
        self._animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._animation.finished.connect(self._on_animation_finished)
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        header = QHBoxLayout()
        header.setContentsMargins(0, 0, 0, 0)
        header.setSpacing(8)

        title_box = QVBoxLayout()
        title_box.setContentsMargins(0, 0, 0, 0)
        title_box.setSpacing(2)
        title = QLabel("Filter", self)
        title.setObjectName("drawerTitle")
        subtitle = QLabel("Filter diterapkan berurutan (AND).", self)
        subtitle.setObjectName("drawerSubtitle")
        subtitle.setWordWrap(True)
        title_box.addWidget(title)
        title_box.addWidget(subtitle)
        header.addLayout(title_box, 1)

        self.close_button = QPushButton("\u00d7", self)
        self.close_button.setObjectName("drawerClose")
        self.close_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.close_button.setToolTip("Tutup drawer")
        self.close_button.clicked.connect(self.hide_drawer)
        header.addWidget(self.close_button)
        layout.addLayout(header)

        self.summary = QLabel("Belum ada filter aktif.", self)
        self.summary.setObjectName("mutedText")
        self.summary.setWordWrap(True)
        layout.addWidget(self.summary)

        self.counts = QLabel("0 case \u00b7 0 event", self)
        self.counts.setObjectName("captionText")
        self.counts.setWordWrap(True)
        layout.addWidget(self.counts)

        self.filter_list = QListWidget(self)
        self.filter_list.setObjectName("drawerFilterList")
        self.filter_list.setSelectionMode(
            QAbstractItemView.SelectionMode.NoSelection
        )
        self.filter_list.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        layout.addWidget(self.filter_list, 1)

        self.manage_button = QPushButton("Kelola di halaman Filter", self)
        self.manage_button.setProperty("variant", "primary")
        self.manage_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.manage_button.clicked.connect(self.manage_requested)
        layout.addWidget(self.manage_button)

        self.reset_button = QPushButton("Reset ke log asli", self)
        self.reset_button.setProperty("variant", "danger")
        self.reset_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.reset_button.clicked.connect(self.reset_requested)
        layout.addWidget(self.reset_button)

    def set_context(
        self,
        log_info: LogInfo | None,
        active_cases: int,
        active_events: int,
        original_cases: int,
        original_events: int,
        filter_descriptions: list[str],
    ) -> None:
        if log_info is None:
            self.summary.setText("Belum ada dataset yang dimuat.")
            self.counts.setText("0 case \u00b7 0 event")
            self.filter_list.clear()
            self.reset_button.setEnabled(False)
            return

        count = len(filter_descriptions)
        if count:
            self.summary.setText(
                f"{count} filter aktif. Periksa ringkasan lalu kelola pipeline."
            )
        else:
            self.summary.setText(
                "Belum ada filter aktif. Log asli ditampilkan tanpa penyaringan."
            )

        self.counts.setText(
            f"{active_cases:,} dari {original_cases:,} case \u00b7 "
            f"{active_events:,} dari {original_events:,} event"
        )
        self.filter_list.clear()
        if filter_descriptions:
            for description in filter_descriptions:
                self.filter_list.addItem(description)
                self.filter_list.item(
                    self.filter_list.count() - 1
                ).setToolTip(description)
        else:
            self.filter_list.addItem("Tidak ada filter aktif.")
        self.reset_button.setEnabled(count > 0)

    def is_open(self) -> bool:
        return self._open

    def show_drawer(self, animated: bool = True) -> None:
        if self.parentWidget() is None:
            return
        self._open = True
        parent = self.parentWidget()
        width = self.width()
        height = parent.height()
        target = QRect(parent.width() - width, 0, width, height)
        self.setGeometry(QRect(parent.width(), 0, width, height))
        self.show()
        self.raise_()
        if not animated:
            self.setGeometry(target)
            return
        self._animation.stop()
        self._animation.setStartValue(self.geometry())
        self._animation.setEndValue(target)
        self._animation.start()

    def hide_drawer(self) -> None:
        if not self._open:
            self.hide()
            return
        self._open = False
        parent = self.parentWidget()
        if parent is None:
            self.hide()
            return
        target = QRect(parent.width(), 0, self.width(), parent.height())
        self._animation.stop()
        self._animation.setStartValue(self.geometry())
        self._animation.setEndValue(target)
        self._animation.start()

    def sync_geometry(self) -> None:
        if not self._open:
            return
        parent = self.parentWidget()
        if parent is None:
            return
        self.setGeometry(
            QRect(
                parent.width() - self.width(),
                0,
                self.width(),
                parent.height(),
            )
        )

    def _on_animation_finished(self) -> None:
        if not self._open:
            self.hide()
            self.closed.emit()

    def keyPressEvent(self, event) -> None:  # noqa: N802 (Qt naming)
        if event.key() == Qt.Key.Key_Escape:
            self.hide_drawer()
            return
        super().keyPressEvent(event)
