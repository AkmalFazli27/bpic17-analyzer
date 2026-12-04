from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QScrollArea, QVBoxLayout, QWidget


class ScrollablePage(QScrollArea):
    """Vertically scrollable page content so nothing is clipped on small screens."""

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        content_min_height: int = 0,
        margins: tuple[int, int, int, int] = (24, 20, 24, 20),
        spacing: int = 16,
    ) -> None:
        super().__init__(parent)
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )

        self.content = QWidget(self)
        self.content.setObjectName("pageContent")
        if content_min_height:
            self.content.setMinimumHeight(content_min_height)

        self.content_layout = QVBoxLayout(self.content)
        self.content_layout.setContentsMargins(*margins)
        self.content_layout.setSpacing(spacing)
        self.setWidget(self.content)


def use_scroll_page(
    page: QWidget,
    *,
    content_min_height: int = 0,
    margins: tuple[int, int, int, int] = (24, 20, 24, 20),
    spacing: int = 16,
) -> QVBoxLayout:
    """Install a scrollable content area on ``page`` and return its layout."""
    outer = page.layout()
    if outer is None:
        outer = QVBoxLayout(page)
    outer.setContentsMargins(0, 0, 0, 0)
    outer.setSpacing(0)

    scroll = ScrollablePage(
        page,
        content_min_height=content_min_height,
        margins=margins,
        spacing=spacing,
    )
    outer.addWidget(scroll)
    page.scroll = scroll
    return scroll.content_layout
