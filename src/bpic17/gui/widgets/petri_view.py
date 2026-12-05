"""Interactive Petri net SVG viewer widget with zoom/pan, markings, legend, and export."""

from __future__ import annotations

import math
import re
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING, Any

from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QImage, QPainter, QWheelEvent
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtSvgWidgets import QGraphicsSvgItem
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QGraphicsScene,
    QGraphicsView,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from bpic17.gui.widgets.empty_state import EmptyState
from bpic17.gui.widgets.info_banner import InfoBanner
from bpic17.gui.widgets.section_card import SectionCard
from bpic17.gui.workers import AnalysisWorker, WorkerRunner
from bpic17.mining.render import (
    format_markings,
    get_petri_legend,
    render_petri_svg,
    summarize_petri_net,
)

if TYPE_CHECKING:
    from bpic17.mining._contract import ModelResult

MIN_ZOOM = 0.05
MAX_ZOOM = 20.0
ZOOM_STEP = 1.2
WHEEL_ZOOM_STEP = 1.15
DEFAULT_PNG_SCALE = 2.0
MAX_PNG_DIMENSION = 8192

_PAGE_EMPTY = 0
_PAGE_LOADING = 1
_PAGE_CANVAS = 2
_PAGE_ERROR = 3

_EXCEPTION_LINE_RE = re.compile(
    r"^(?:[A-Za-z_][A-Za-z0-9_.]*(?:Error|Exception)):\s*(.*)$"
)


def _extract_friendly_error(tb_text: str) -> tuple[str, str]:
    """Split a traceback string into ``(friendly_message, technical_details)``."""
    cleaned = (tb_text or "").strip()
    if not cleaned:
        return "Gagal merender Petri net.", ""

    lines = cleaned.splitlines()
    # Look for the exception header line after the last traceback frame.
    exc_index: int | None = None
    for idx in range(len(lines) - 1, -1, -1):
        line = lines[idx]
        if line.startswith((" ", "\t", "File ", "Traceback ")):
            if exc_index is not None:
                break
            continue
        match = _EXCEPTION_LINE_RE.match(line)
        if match:
            exc_index = idx
            break

    if exc_index is not None:
        first_line = _EXCEPTION_LINE_RE.match(lines[exc_index]).group(1).strip()  # type: ignore[union-attr]
        tail_lines = [first_line] if first_line else []
        tail_lines.extend(lines[exc_index + 1 :])
        friendly = "\n".join(tail_lines).strip()
        if friendly:
            return friendly, cleaned

    non_empty = [line.strip() for line in lines if line.strip()]
    return (non_empty[-1] if non_empty else "Gagal merender Petri net."), cleaned


def _sanitize_filename_part(value: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_-]+", "_", value.strip()).strip("_")
    return cleaned or "model"


def export_svg_file(svg_bytes: bytes, path: str | Path) -> Path:
    """Write raw SVG bytes to ``path`` and return the resolved ``Path``."""
    if not svg_bytes or b"<svg" not in svg_bytes.lower():
        raise ValueError("Konten SVG tidak tersedia atau tidak valid untuk diekspor.")

    target = Path(path)
    if target.suffix.lower() != ".svg":
        target = target.with_suffix(".svg")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(svg_bytes)
    return target


def render_svg_to_png_bytes(
    svg_bytes: bytes,
    *,
    scale: float = DEFAULT_PNG_SCALE,
    max_dimension: int = MAX_PNG_DIMENSION,
) -> bytes:
    """Render SVG bytes to a readable high-DPI PNG image on a white background."""
    if not svg_bytes or b"<svg" not in svg_bytes.lower():
        raise ValueError("Konten SVG tidak tersedia atau tidak valid untuk dikonversi.")

    renderer = QSvgRenderer(QByteArray(svg_bytes))
    if not renderer.isValid():
        raise ValueError("SVG tidak dapat dibaca oleh QSvgRenderer.")

    size = renderer.defaultSize()
    if not size.isValid() or size.width() <= 0 or size.height() <= 0:
        view_box = renderer.viewBoxF()
        if view_box.isValid() and view_box.width() > 0 and view_box.height() > 0:
            size = QSize(
                max(1, math.ceil(view_box.width())),
                max(1, math.ceil(view_box.height())),
            )
        else:
            size = QSize(1024, 512)

    effective_scale = max(0.25, float(scale))
    width = max(1, int(round(size.width() * effective_scale)))
    height = max(1, int(round(size.height() * effective_scale)))

    longest = max(width, height)
    if max_dimension > 0 and longest > max_dimension:
        ratio = max_dimension / float(longest)
        width = max(1, int(round(width * ratio)))
        height = max(1, int(round(height * ratio)))

    image = QImage(width, height, QImage.Format.Format_ARGB32)
    if image.isNull():
        raise RuntimeError(
            f"Gagal mengalokasikan gambar PNG berukuran {width}x{height} piksel."
        )

    image.fill(QColor(Qt.GlobalColor.white))
    painter = QPainter(image)
    try:
        painter.setRenderHints(
            QPainter.RenderHint.Antialiasing
            | QPainter.RenderHint.TextAntialiasing
            | QPainter.RenderHint.SmoothPixmapTransform
        )
        renderer.render(painter, QRectF(0.0, 0.0, float(width), float(height)))
    finally:
        painter.end()

    output = QByteArray()
    buffer = QBuffer(output)
    if not buffer.open(QIODevice.OpenModeFlag.WriteOnly):
        raise RuntimeError("Gagal membuka buffer untuk menyandikan PNG.")
    try:
        ok = image.save(buffer, "PNG")
    finally:
        buffer.close()

    if not ok or output.isEmpty():
        raise RuntimeError("Gagal menyandikan gambar ke format PNG.")

    return bytes(output)


def export_png_file(
    svg_bytes: bytes,
    path: str | Path,
    *,
    scale: float = DEFAULT_PNG_SCALE,
    max_dimension: int = MAX_PNG_DIMENSION,
) -> Path:
    """Render SVG bytes to PNG and write the resulting image to ``path``."""
    png_bytes = render_svg_to_png_bytes(
        svg_bytes,
        scale=scale,
        max_dimension=max_dimension,
    )
    target = Path(path)
    if target.suffix.lower() != ".png":
        target = target.with_suffix(".png")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(png_bytes)
    return target


class _PetriGraphicsView(QGraphicsView):
    """Zoomable, pannable QGraphicsView hosting a QGraphicsSvgItem."""

    zoom_changed = Signal(float)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._scene = QGraphicsScene(self)
        self.setScene(self._scene)

        self._svg_renderer: QSvgRenderer | None = None
        self._svg_item: QGraphicsSvgItem | None = None
        self._needs_initial_fit = False

        self.setBackgroundBrush(QBrush(QColor(Qt.GlobalColor.white)))
        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setRenderHints(
            QPainter.RenderHint.Antialiasing
            | QPainter.RenderHint.TextAntialiasing
            | QPainter.RenderHint.SmoothPixmapTransform
        )
        self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        self.setTransformationAnchor(
            QGraphicsView.ViewportAnchor.AnchorUnderMouse
        )
        self.setResizeAnchor(QGraphicsView.ViewportAnchor.AnchorViewCenter)
        self.setViewportUpdateMode(
            QGraphicsView.ViewportUpdateMode.SmartViewportUpdate
        )
        self.setMinimumHeight(280)
        self.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Expanding,
        )

    @property
    def has_svg(self) -> bool:
        return self._svg_item is not None

    @property
    def zoom_factor(self) -> float:
        return float(self.transform().m11())

    def clear_svg(self) -> None:
        self._scene.clear()
        self._svg_item = None
        self._svg_renderer = None
        self._needs_initial_fit = False
        self.resetTransform()
        self.zoom_changed.emit(1.0)

    def load_svg_bytes(self, svg_bytes: bytes) -> bool:
        renderer = QSvgRenderer(QByteArray(svg_bytes))
        if not renderer.isValid():
            return False

        self.clear_svg()
        item = QGraphicsSvgItem()
        item.setSharedRenderer(renderer)
        self._scene.addItem(item)

        bounds = item.boundingRect()
        if not bounds.isValid() or bounds.isEmpty():
            size = renderer.defaultSize()
            bounds = QRectF(0.0, 0.0, max(1.0, float(size.width())), max(1.0, float(size.height())))
        self._scene.setSceneRect(bounds.adjusted(-16.0, -16.0, 16.0, 16.0))

        self._svg_renderer = renderer
        self._svg_item = item
        self._needs_initial_fit = True
        self.fit_to_view()
        return True

    def set_zoom_factor(self, factor: float) -> None:
        clamped = max(MIN_ZOOM, min(MAX_ZOOM, float(factor)))
        current = self.zoom_factor
        if current <= 0:
            self.resetTransform()
            self.scale(clamped, clamped)
        else:
            ratio = clamped / current
            self.scale(ratio, ratio)
        self._needs_initial_fit = False
        self.zoom_changed.emit(self.zoom_factor)

    def zoom_by(self, factor: float) -> None:
        if not self.has_svg:
            return
        self.set_zoom_factor(self.zoom_factor * factor)

    def zoom_in(self) -> None:
        self.zoom_by(ZOOM_STEP)

    def zoom_out(self) -> None:
        self.zoom_by(1.0 / ZOOM_STEP)

    def reset_zoom(self) -> None:
        if not self.has_svg:
            return
        self.resetTransform()
        self._needs_initial_fit = False
        self.zoom_changed.emit(self.zoom_factor)

    def fit_to_view(self) -> None:
        if not self.has_svg:
            return
        rect = self._scene.sceneRect()
        if rect.isNull() or rect.isEmpty():
            return
        if self.viewport().width() > 20 and self.viewport().height() > 20:
            self.fitInView(rect, Qt.AspectRatioMode.KeepAspectRatio)
            # Clamp extreme auto-zoom on tiny test nets
            if self.zoom_factor > MAX_ZOOM or self.zoom_factor < MIN_ZOOM:
                self.set_zoom_factor(self.zoom_factor)
            else:
                self.zoom_changed.emit(self.zoom_factor)
            self._needs_initial_fit = False
        else:
            self.resetTransform()
            self._needs_initial_fit = True
            self.zoom_changed.emit(self.zoom_factor)

    def wheelEvent(self, event: QWheelEvent) -> None:
        if not self.has_svg:
            super().wheelEvent(event)
            return
        delta = event.angleDelta().y()
        if delta == 0:
            super().wheelEvent(event)
            return
        factor = WHEEL_ZOOM_STEP if delta > 0 else 1.0 / WHEEL_ZOOM_STEP
        self.zoom_by(factor)
        event.accept()

    def resizeEvent(self, event) -> None:  # type: ignore[override]
        super().resizeEvent(event)
        if self._needs_initial_fit and self.has_svg:
            self.fit_to_view()


class _LegendSymbolWidget(QWidget):
    """Tiny vector preview of each PM4Py Petri net symbol."""

    def __init__(self, kind: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._kind = kind
        self.setFixedSize(26, 20)

    def paintEvent(self, event) -> None:  # type: ignore[override]
        painter = QPainter(self)
        try:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            cx = self.width() / 2.0
            cy = self.height() / 2.0
            pen = painter.pen()
            pen.setColor(QColor("#111827"))
            pen.setWidthF(1.3)
            painter.setPen(pen)

            if self._kind == "initial_place":
                painter.setBrush(QBrush(QColor("#FFFFFF")))
                painter.drawEllipse(QRectF(cx - 8, cy - 8, 16, 16))
                painter.setBrush(QBrush(QColor("#111827")))
                painter.drawEllipse(QRectF(cx - 3.5, cy - 3.5, 7, 7))
            elif self._kind == "final_place":
                painter.setBrush(QBrush(QColor("#FFFFFF")))
                painter.drawEllipse(QRectF(cx - 8.5, cy - 8.5, 17, 17))
                painter.drawEllipse(QRectF(cx - 6.0, cy - 6.0, 12, 12))
                painter.setBrush(QBrush(QColor("#111827")))
                painter.drawRect(QRectF(cx - 3.0, cy - 3.0, 6, 6))
            elif self._kind == "place":
                painter.setBrush(QBrush(QColor("#FFFFFF")))
                painter.drawEllipse(QRectF(cx - 8, cy - 8, 16, 16))
            elif self._kind == "transition":
                painter.setBrush(QBrush(QColor("#FFFFFF")))
                painter.drawRect(QRectF(cx - 10, cy - 6.5, 20, 13))
            elif self._kind == "silent_transition":
                painter.setBrush(QBrush(QColor("#111827")))
                painter.drawRect(QRectF(cx - 8, cy - 6.5, 16, 13))
            elif self._kind == "arc":
                painter.drawLine(3, int(cy), 21, int(cy))
                painter.drawLine(17, int(cy) - 3, 21, int(cy))
                painter.drawLine(17, int(cy) + 3, 21, int(cy))
        finally:
            painter.end()


class PetriView(SectionCard):
    """Complete Petri net visualization panel with zoom/pan, markings, legend, and export.

    Designed for direct integration by Anggota 5's Discovery panel:
    - ``set_model(model_result)`` renders asynchronously via ``WorkerRunner``
      while guarding against stale results using ``data_signature``.
    - ``clear()`` cancels/ignores pending renders and resets to the empty state.
    - ``show_error(message, details="")`` clears any previous diagram and shows
      a clear inline error banner.
    """

    render_started = Signal()
    render_finished = Signal(str)
    render_failed = Signal(str)
    export_succeeded = Signal(str)
    export_failed = Signal(str)

    def __init__(
        self,
        title: str = "Visualisasi Petri Net",
        subtitle: str = "Zoom dengan roda mouse, geser dengan drag, dan ekspor ke SVG atau PNG.",
        *,
        worker_runner: WorkerRunner | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(title, subtitle, parent)
        self._runner = (
            worker_runner
            if worker_runner is not None
            else WorkerRunner(self, max_threads=1)
        )
        self._current_model: ModelResult | None = None
        self._expected_signature: str | None = None
        self._svg_bytes: bytes | None = None
        self._render_token: int = 0
        self._is_rendering: bool = False

        self._build_body()
        self._set_controls_enabled(False)

    def _build_body(self) -> None:
        # 1. Toolbar: zoom controls + export actions
        toolbar = QHBoxLayout()
        toolbar.setContentsMargins(0, 0, 0, 0)
        toolbar.setSpacing(6)

        self.zoom_out_button = QPushButton("−", self)
        self.zoom_out_button.setToolTip("Perkecil tampilan Petri net")
        self.zoom_out_button.setMinimumWidth(48)
        self.zoom_out_button.clicked.connect(self.zoom_out)
        toolbar.addWidget(self.zoom_out_button)

        self.zoom_label = QLabel("100%", self)
        self.zoom_label.setObjectName("captionText")
        self.zoom_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.zoom_label.setMinimumWidth(48)
        toolbar.addWidget(self.zoom_label)

        self.zoom_in_button = QPushButton("+", self)
        self.zoom_in_button.setToolTip("Perbesar tampilan Petri net")
        self.zoom_in_button.setMinimumWidth(48)
        self.zoom_in_button.clicked.connect(self.zoom_in)
        toolbar.addWidget(self.zoom_in_button)

        self.fit_button = QPushButton("Fit", self)
        self.fit_button.setToolTip("Sesuaikan Petri net agar pas di area tampilan")
        self.fit_button.clicked.connect(self.fit_to_view)
        toolbar.addWidget(self.fit_button)

        self.reset_zoom_button = QPushButton("100%", self)
        self.reset_zoom_button.setToolTip("Kembalikan zoom ke 100%")
        self.reset_zoom_button.clicked.connect(self.reset_zoom)
        toolbar.addWidget(self.reset_zoom_button)

        toolbar.addStretch(1)

        self.export_svg_button = QPushButton("Ekspor SVG", self)
        self.export_svg_button.setToolTip("Simpan Petri net sebagai berkas vektor SVG")
        self.export_svg_button.clicked.connect(lambda: self.export_svg())
        toolbar.addWidget(self.export_svg_button)

        self.export_png_button = QPushButton("Ekspor PNG", self)
        self.export_png_button.setProperty("variant", "primary")
        self.export_png_button.setToolTip("Simpan Petri net sebagai gambar PNG resolusi tinggi")
        self.export_png_button.clicked.connect(lambda: self.export_png())
        toolbar.addWidget(self.export_png_button)

        self.add_layout(toolbar)

        # Inline feedback banner (for export success/failure)
        self.status_banner = InfoBanner("info", "", "", self)
        self.status_banner.setVisible(False)
        self.add_widget(self.status_banner)

        # 2. Main viewport stack (Empty / Loading / Canvas / Error)
        self.stack = QStackedWidget(self)
        self.stack.setMinimumHeight(300)

        self.empty_state = EmptyState(
            icon="⬡",
            title="Belum ada model Petri net",
            description=(
                "Jalankan Process Discovery (Alpha Miner atau Inductive Miner) "
                "untuk menampilkan model Petri net di sini."
            ),
            parent=self,
        )
        self.stack.addWidget(self.empty_state)

        loading_page = QWidget(self)
        loading_layout = QVBoxLayout(loading_page)
        loading_layout.setContentsMargins(24, 24, 24, 24)
        loading_layout.setSpacing(10)
        loading_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.loading_label = QLabel("Sedang merender Petri net dengan Graphviz...", loading_page)
        self.loading_label.setObjectName("sectionTitle")
        self.loading_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.loading_label.setWordWrap(True)
        loading_layout.addWidget(self.loading_label)

        self.loading_hint = QLabel(
            "Model dengan banyak aktivitas dan place mungkin memerlukan beberapa detik.",
            loading_page,
        )
        self.loading_hint.setObjectName("captionText")
        self.loading_hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.loading_hint.setWordWrap(True)
        loading_layout.addWidget(self.loading_hint)

        self.loading_bar = QProgressBar(loading_page)
        self.loading_bar.setRange(0, 0)
        self.loading_bar.setFixedHeight(8)
        self.loading_bar.setMaximumWidth(320)
        loading_layout.addWidget(self.loading_bar, 0, Qt.AlignmentFlag.AlignHCenter)
        self.stack.addWidget(loading_page)

        self.graphics_view = _PetriGraphicsView(self)
        self.graphics_view.zoom_changed.connect(self._on_zoom_changed)
        self.stack.addWidget(self.graphics_view)

        error_page = QWidget(self)
        error_layout = QVBoxLayout(error_page)
        error_layout.setContentsMargins(12, 12, 12, 12)
        error_layout.setSpacing(8)
        error_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        self.error_banner = InfoBanner("danger", "", "", error_page)
        error_layout.addWidget(self.error_banner)
        error_layout.addStretch(1)
        self.stack.addWidget(error_page)

        self.stack.setCurrentIndex(_PAGE_EMPTY)
        self.add_widget(self.stack, 1)

        # 3 & 4. Scrollable info area: Markings & Net summary + Symbol Legend
        self.info_scroll = QScrollArea(self)
        self.info_scroll.setWidgetResizable(True)
        self.info_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.info_scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        self.info_scroll.setMinimumHeight(110)
        self.info_scroll.setMaximumHeight(220)
        self.info_scroll.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Preferred,
        )

        info_container = QWidget(self.info_scroll)
        info_layout = QVBoxLayout(info_container)
        info_layout.setContentsMargins(0, 0, 0, 0)
        info_layout.setSpacing(8)

        # Markings & Net summary panel
        meta_frame = QFrame(info_container)
        meta_frame.setFrameShape(QFrame.Shape.StyledPanel)
        meta_layout = QGridLayout(meta_frame)
        meta_layout.setContentsMargins(10, 8, 10, 8)
        meta_layout.setHorizontalSpacing(12)
        meta_layout.setVerticalSpacing(4)

        im_title = QLabel("Initial Marking:", meta_frame)
        im_title.setObjectName("statLabel")
        self.initial_marking_label = QLabel("-", meta_frame)
        self.initial_marking_label.setObjectName("valueText")
        self.initial_marking_label.setWordWrap(True)
        self.initial_marking_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )

        fm_title = QLabel("Final Marking:", meta_frame)
        fm_title.setObjectName("statLabel")
        self.final_marking_label = QLabel("-", meta_frame)
        self.final_marking_label.setObjectName("valueText")
        self.final_marking_label.setWordWrap(True)
        self.final_marking_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )

        stats_title = QLabel("Struktur Net:", meta_frame)
        stats_title.setObjectName("statLabel")
        self.stats_label = QLabel("-", meta_frame)
        self.stats_label.setObjectName("captionText")
        self.stats_label.setWordWrap(True)

        meta_layout.addWidget(im_title, 0, 0, Qt.AlignmentFlag.AlignTop)
        meta_layout.addWidget(self.initial_marking_label, 0, 1)
        meta_layout.addWidget(fm_title, 1, 0, Qt.AlignmentFlag.AlignTop)
        meta_layout.addWidget(self.final_marking_label, 1, 1)
        meta_layout.addWidget(stats_title, 2, 0, Qt.AlignmentFlag.AlignTop)
        meta_layout.addWidget(self.stats_label, 2, 1)
        meta_layout.setColumnStretch(1, 1)
        info_layout.addWidget(meta_frame)

        # Symbol Legend panel (derived from PM4Py DOT output)
        legend_frame = QFrame(info_container)
        legend_frame.setFrameShape(QFrame.Shape.StyledPanel)
        legend_outer = QVBoxLayout(legend_frame)
        legend_outer.setContentsMargins(10, 8, 10, 8)
        legend_outer.setSpacing(6)

        legend_title = QLabel("Legenda Simbol Petri Net (PM4Py)", legend_frame)
        legend_title.setObjectName("statLabel")
        legend_outer.addWidget(legend_title)

        legend_grid = QGridLayout()
        legend_grid.setContentsMargins(0, 0, 0, 0)
        legend_grid.setHorizontalSpacing(14)
        legend_grid.setVerticalSpacing(4)

        self.legend_entries: list[dict[str, str]] = get_petri_legend()
        for idx, item in enumerate(self.legend_entries):
            cell = QWidget(legend_frame)
            cell_layout = QHBoxLayout(cell)
            cell_layout.setContentsMargins(0, 0, 0, 0)
            cell_layout.setSpacing(6)

            icon_widget = _LegendSymbolWidget(item["kind"], cell)
            cell_layout.addWidget(icon_widget, 0, Qt.AlignmentFlag.AlignVCenter)

            text_label = QLabel(
                f"<b>{item['label']}</b>: {item['description']}",
                cell,
            )
            text_label.setObjectName("captionText")
            text_label.setWordWrap(True)
            cell_layout.addWidget(text_label, 1)

            legend_grid.addWidget(cell, idx // 2, idx % 2)

        legend_grid.setColumnStretch(0, 1)
        legend_grid.setColumnStretch(1, 1)
        legend_outer.addLayout(legend_grid)
        info_layout.addWidget(legend_frame)

        self.info_scroll.setWidget(info_container)
        self.add_widget(self.info_scroll, 0)

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------
    @property
    def data_signature(self) -> str | None:
        return self._expected_signature

    @property
    def svg_bytes(self) -> bytes | None:
        return self._svg_bytes

    @property
    def has_svg(self) -> bool:
        return self._svg_bytes is not None and self.graphics_view.has_svg

    @property
    def is_rendering(self) -> bool:
        return self._is_rendering

    @property
    def worker_runner(self) -> WorkerRunner:
        return self._runner

    @property
    def zoom_factor(self) -> float:
        return self.graphics_view.zoom_factor

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def set_model(
        self,
        model_result: ModelResult | None,
        *,
        render_fn: Callable[[Any, Any, Any], bytes] | None = None,
    ) -> None:
        """Render ``model_result`` asynchronously via ``WorkerRunner``.

        Clears any previous diagram immediately so stale models are never shown
        while loading or after an error. Late completions whose
        ``data_signature`` no longer matches are silently ignored.
        """
        if model_result is None:
            self.clear()
            return

        net = getattr(model_result, "net", None)
        im = getattr(model_result, "im", None)
        fm = getattr(model_result, "fm", None)
        signature = getattr(model_result, "data_signature", None)

        self._render_token += 1
        token = self._render_token
        self._current_model = model_result
        self._expected_signature = signature
        self._svg_bytes = None
        self._is_rendering = True

        self.graphics_view.clear_svg()
        self.status_banner.clear()
        self.error_banner.clear()
        self._set_controls_enabled(False)
        self._update_markings_and_stats(net, im, fm)

        self.stack.setCurrentIndex(_PAGE_LOADING)
        self.render_started.emit()

        fn = render_fn if render_fn is not None else render_petri_svg
        worker = AnalysisWorker(fn, net, im, fm)
        self._runner.start(
            worker,
            on_finished=lambda result, t=token, sig=signature: self._on_render_finished(
                t, sig, result
            ),
            on_error=lambda tb, t=token, sig=signature: self._on_render_error(
                t, sig, tb
            ),
        )

    def set_svg_bytes(
        self,
        svg_bytes: bytes,
        *,
        data_signature: str | None = None,
    ) -> bool:
        """Display already-rendered SVG bytes directly."""
        self._render_token += 1
        self._is_rendering = False
        self._expected_signature = data_signature
        self.status_banner.clear()
        self.error_banner.clear()
        return self._apply_svg_bytes(svg_bytes)

    def invalidate_if_signature_changed(self, signature: str | None) -> bool:
        """Clear the view if the active dataset signature changed."""
        if self._expected_signature != signature and (
            self._current_model is not None
            or self._svg_bytes is not None
            or self._is_rendering
            or self._expected_signature is not None
        ):
            self.clear()
            return True
        return False

    def show_error(self, message: str, details: str = "") -> None:
        """Clear any previous diagram and show an inline error message."""
        self._render_token += 1
        self._is_rendering = False
        self._display_error(message, details)

    def clear(self) -> None:
        """Reset the viewer and cancel/ignore any in-flight render."""
        self._render_token += 1
        self._current_model = None
        self._expected_signature = None
        self._svg_bytes = None
        self._is_rendering = False
        self.graphics_view.clear_svg()
        self.status_banner.clear()
        self.error_banner.clear()
        self.initial_marking_label.setText("-")
        self.final_marking_label.setText("-")
        self.stats_label.setText("-")
        self._set_controls_enabled(False)
        self.stack.setCurrentIndex(_PAGE_EMPTY)

    # ------------------------------------------------------------------
    # Zoom controls
    # ------------------------------------------------------------------
    def zoom_in(self) -> None:
        self.graphics_view.zoom_in()

    def zoom_out(self) -> None:
        self.graphics_view.zoom_out()

    def fit_to_view(self) -> None:
        self.graphics_view.fit_to_view()

    def reset_zoom(self) -> None:
        self.graphics_view.reset_zoom()

    # ------------------------------------------------------------------
    # Export controls
    # ------------------------------------------------------------------
    def _default_export_stem(self) -> str:
        if self._current_model is not None:
            algo = getattr(self._current_model, "algorithm", "") or ""
            if algo:
                return f"petri_net_{_sanitize_filename_part(str(algo))}"
        return "petri_net"

    def export_svg(self, path: str | Path | None = None) -> Path | None:
        """Export the currently displayed Petri net as an SVG file."""
        if not self._svg_bytes:
            msg = "Belum ada gambar Petri net yang siap diekspor ke SVG."
            self._show_status("warning", msg)
            self.export_failed.emit(msg)
            return None

        target_path = path
        if target_path is None:
            chosen, _ = QFileDialog.getSaveFileName(
                self,
                "Simpan Petri Net sebagai SVG",
                f"{self._default_export_stem()}.svg",
                "SVG Image (*.svg)",
            )
            if not chosen:
                return None
            target_path = chosen

        try:
            saved = export_svg_file(self._svg_bytes, target_path)
        except Exception as exc:
            msg = f"Gagal mengekspor SVG: {exc}"
            self._show_status("danger", msg)
            self.export_failed.emit(msg)
            return None

        self._show_status("success", f"SVG berhasil disimpan ke {saved}")
        self.export_succeeded.emit(str(saved))
        return saved

    def export_png(
        self,
        path: str | Path | None = None,
        *,
        scale: float = DEFAULT_PNG_SCALE,
    ) -> Path | None:
        """Export the currently displayed Petri net as a high-DPI PNG file."""
        if not self._svg_bytes:
            msg = "Belum ada gambar Petri net yang siap diekspor ke PNG."
            self._show_status("warning", msg)
            self.export_failed.emit(msg)
            return None

        target_path = path
        if target_path is None:
            chosen, _ = QFileDialog.getSaveFileName(
                self,
                "Simpan Petri Net sebagai PNG",
                f"{self._default_export_stem()}.png",
                "PNG Image (*.png)",
            )
            if not chosen:
                return None
            target_path = chosen

        try:
            saved = export_png_file(self._svg_bytes, target_path, scale=scale)
        except Exception as exc:
            msg = f"Gagal mengekspor PNG: {exc}"
            self._show_status("danger", msg)
            self.export_failed.emit(msg)
            return None

        self._show_status("success", f"PNG berhasil disimpan ke {saved}")
        self.export_succeeded.emit(str(saved))
        return saved

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
    def _is_stale(self, token: int, signature: str | None) -> bool:
        return token != self._render_token or signature != self._expected_signature

    def _on_render_finished(
        self,
        token: int,
        signature: str | None,
        result: object,
    ) -> None:
        if self._is_stale(token, signature):
            return

        self._is_rendering = False
        if not isinstance(result, (bytes, bytearray)) or not result:
            self._display_error(
                "Hasil render Petri net kosong atau bukan SVG yang valid."
            )
            self.render_failed.emit(
                "Hasil render Petri net kosong atau bukan SVG yang valid."
            )
            return

        svg_bytes = bytes(result)
        if not self._apply_svg_bytes(svg_bytes):
            msg = "SVG hasil Graphviz tidak dapat dimuat oleh viewer."
            self._display_error(msg)
            self.render_failed.emit(msg)
            return

        self.render_finished.emit(signature or "")

    def _on_render_error(
        self,
        token: int,
        signature: str | None,
        tb_text: str,
    ) -> None:
        if self._is_stale(token, signature):
            return

        self._is_rendering = False
        friendly, details = _extract_friendly_error(tb_text)
        self._display_error(friendly, details)
        self.render_failed.emit(friendly)

    def _apply_svg_bytes(self, svg_bytes: bytes) -> bool:
        if not self.graphics_view.load_svg_bytes(svg_bytes):
            self._svg_bytes = None
            self._set_controls_enabled(False)
            return False

        self._svg_bytes = svg_bytes
        self._set_controls_enabled(True)
        self.stack.setCurrentIndex(_PAGE_CANVAS)
        self._on_zoom_changed(self.graphics_view.zoom_factor)
        return True

    def _display_error(self, message: str, details: str = "") -> None:
        self._svg_bytes = None
        self.graphics_view.clear_svg()
        self.status_banner.clear()
        self._set_controls_enabled(False)
        self.error_banner.set_level("danger")
        self.error_banner.set_message(message, details)
        self.stack.setCurrentIndex(_PAGE_ERROR)

    def _update_markings_and_stats(self, net: Any, im: Any, fm: Any) -> None:
        im_text, fm_text = format_markings(im, fm)
        self.initial_marking_label.setText(im_text)
        self.final_marking_label.setText(fm_text)

        counts = summarize_petri_net(net, im, fm)
        self.stats_label.setText(
            f"Place: {counts['n_places']:,} · "
            f"Transisi: {counts['n_transitions']:,} "
            f"({counts['n_visible_transitions']:,} aktivitas, "
            f"{counts['n_silent_transitions']:,} silent) · "
            f"Arc: {counts['n_arcs']:,}"
        )

    def _set_controls_enabled(self, enabled: bool) -> None:
        for button in (
            self.zoom_out_button,
            self.zoom_in_button,
            self.fit_button,
            self.reset_zoom_button,
            self.export_svg_button,
            self.export_png_button,
        ):
            button.setEnabled(enabled)
        if not enabled:
            self.zoom_label.setText("100%")

    def _on_zoom_changed(self, factor: float) -> None:
        percent = max(1, int(round(factor * 100.0)))
        self.zoom_label.setText(f"{percent}%")

    def _show_status(self, level: str, message: str, details: str = "") -> None:
        self.status_banner.set_level(level)
        self.status_banner.set_message(message, details)


__all__ = [
    "DEFAULT_PNG_SCALE",
    "MAX_PNG_DIMENSION",
    "MAX_ZOOM",
    "MIN_ZOOM",
    "PetriView",
    "export_png_file",
    "export_svg_file",
    "render_svg_to_png_bytes",
]
