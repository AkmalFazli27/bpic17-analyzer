from __future__ import annotations

import threading
from dataclasses import dataclass
from typing import Any

import pytest
from pm4py.objects.petri_net.obj import Marking, PetriNet
from pm4py.objects.petri_net.utils import petri_utils

pytest.importorskip("PySide6")

from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtGui import QImage, QWheelEvent

from bpic17.gui.widgets.petri_view import (
    PetriView,
    export_png_file,
    export_svg_file,
    render_svg_to_png_bytes,
)
from bpic17.mining.render import GraphvizNotFoundError, check_graphviz
from tests.gui_helpers import wait_until

_HAS_DOT = check_graphviz()[0]

_SAMPLE_SVG = (
    b'<?xml version="1.0" encoding="UTF-8"?>\n'
    b'<svg xmlns="http://www.w3.org/2000/svg" width="240" height="120" viewBox="0 0 240 120">\n'
    b'  <rect x="0" y="0" width="240" height="120" fill="#ffffff"/>\n'
    b'  <circle cx="40" cy="60" r="20" fill="#ffffff" stroke="#000000" stroke-width="2"/>\n'
    b'  <circle cx="40" cy="60" r="6" fill="#000000"/>\n'
    b'  <rect x="90" y="42" width="60" height="36" fill="#ffffff" stroke="#000000" stroke-width="2"/>\n'
    b'  <text x="120" y="64" text-anchor="middle" font-size="12">Register</text>\n'
    b'  <circle cx="200" cy="60" r="20" fill="#ffffff" stroke="#000000" stroke-width="2"/>\n'
    b'  <circle cx="200" cy="60" r="15" fill="none" stroke="#000000" stroke-width="2"/>\n'
    b'  <rect x="194" y="54" width="12" height="12" fill="#000000"/>\n'
    b"</svg>\n"
)

_ALT_SVG = _SAMPLE_SVG.replace(b"Register", b"Approve")


@dataclass
class _StubModelResult:
    algorithm: str
    params: dict[str, Any]
    net: Any
    im: Any
    fm: Any
    n_cases: int
    n_events: int
    discovery_seconds: float
    pm4py_version: str
    data_signature: str


def _make_stub_model(signature: str = "sig-1", algorithm: str = "inductive") -> _StubModelResult:
    net = PetriNet("gui_test")
    p_start = PetriNet.Place("source")
    p_end = PetriNet.Place("sink")
    t_reg = PetriNet.Transition("t1", "Register")
    t_tau = PetriNet.Transition("t2", None)
    net.places.update({p_start, p_end})
    net.transitions.update({t_reg, t_tau})
    petri_utils.add_arc_from_to(p_start, t_reg, net)
    petri_utils.add_arc_from_to(t_reg, p_end, net)
    petri_utils.add_arc_from_to(p_start, t_tau, net)
    petri_utils.add_arc_from_to(t_tau, p_end, net)
    return _StubModelResult(
        algorithm=algorithm,
        params={},
        net=net,
        im=Marking({p_start: 1}),
        fm=Marking({p_end: 1}),
        n_cases=2,
        n_events=4,
        discovery_seconds=0.05,
        pm4py_version="2.7.test",
        data_signature=signature,
    )


def test_petri_view_initial_state(qt_app):
    view = PetriView()

    assert not view.has_svg
    assert view.svg_bytes is None
    assert view.data_signature is None
    assert not view.export_svg_button.isEnabled()
    assert not view.export_png_button.isEnabled()
    assert not view.zoom_in_button.isEnabled()
    assert not view.fit_button.isEnabled()
    assert view.initial_marking_label.text() == "-"
    assert view.final_marking_label.text() == "-"
    assert len(view.legend_entries) >= 6


def test_petri_view_set_model_renders_async_and_supports_zoom_and_clear(qt_app):
    view = PetriView()
    view.resize(640, 480)
    finished_sigs: list[str] = []
    view.render_finished.connect(finished_sigs.append)

    model = _make_stub_model(signature="sig-alpha")
    view.set_model(model, render_fn=lambda _n, _im, _fm: _SAMPLE_SVG)

    assert wait_until(qt_app, view.worker_runner, lambda: view.has_svg)
    assert finished_sigs == ["sig-alpha"]
    assert view.data_signature == "sig-alpha"
    assert view.svg_bytes == _SAMPLE_SVG
    assert view.initial_marking_label.text() == "source: 1"
    assert view.final_marking_label.text() == "sink: 1"
    assert "Place: 2" in view.stats_label.text()
    assert view.export_svg_button.isEnabled()
    assert view.export_png_button.isEnabled()

    view.reset_zoom()
    assert view.zoom_factor == pytest.approx(1.0, rel=1e-2)
    view.zoom_in()
    assert view.zoom_factor > 1.0
    zoomed_in = view.zoom_factor
    view.zoom_out()
    assert view.zoom_factor < zoomed_in

    # Mouse wheel zoom in/out
    before_wheel = view.zoom_factor
    wheel_in = QWheelEvent(
        QPointF(100.0, 100.0),
        QPointF(100.0, 100.0),
        QPoint(0, 0),
        QPoint(0, 120),
        Qt.MouseButton.NoButton,
        Qt.KeyboardModifier.NoModifier,
        Qt.ScrollPhase.NoScrollPhase,
        False,
    )
    view.graphics_view.wheelEvent(wheel_in)
    assert view.zoom_factor > before_wheel

    view.fit_to_view()
    assert view.zoom_factor > 0

    view.clear()
    assert not view.has_svg
    assert view.svg_bytes is None
    assert view.data_signature is None
    assert view.initial_marking_label.text() == "-"
    assert view.final_marking_label.text() == "-"
    assert not view.export_svg_button.isEnabled()


def test_petri_view_ignores_stale_render_after_signature_change(qt_app):
    view = PetriView()
    gate = threading.Event()
    started = threading.Event()

    def _slow_render(_net, _im, _fm) -> bytes:
        started.set()
        gate.wait(timeout=3.0)
        return _SAMPLE_SVG

    old_model = _make_stub_model(signature="sig-old")
    new_model = _make_stub_model(signature="sig-new")

    view.set_model(old_model, render_fn=_slow_render)
    assert started.wait(timeout=2.0)

    # New model arrives before the old render finishes.
    view.set_model(new_model, render_fn=lambda _n, _im, _fm: _ALT_SVG)
    gate.set()

    assert wait_until(
        qt_app,
        view.worker_runner,
        lambda: view.worker_runner.active_worker_count == 0 and view.has_svg,
    )
    assert view.data_signature == "sig-new"
    assert view.svg_bytes == _ALT_SVG

    # Invalidating with a different signature clears the view.
    assert view.invalidate_if_signature_changed("sig-brand-new") is True
    assert not view.has_svg
    assert view.data_signature is None


def test_petri_view_error_clears_previous_diagram_and_shows_guidance(qt_app):
    view = PetriView()
    model_ok = _make_stub_model(signature="sig-1")
    view.set_model(model_ok, render_fn=lambda _n, _im, _fm: _SAMPLE_SVG)
    assert wait_until(qt_app, view.worker_runner, lambda: view.has_svg)

    errors: list[str] = []
    view.render_failed.connect(errors.append)

    def _missing_graphviz(_n, _im, _fm) -> bytes:
        raise GraphvizNotFoundError(
            "Program 'dot' (Graphviz) tidak ditemukan di PATH.\n"
            "Install Graphviz di Windows."
        )

    model_fail = _make_stub_model(signature="sig-2")
    view.set_model(model_fail, render_fn=_missing_graphviz)

    assert wait_until(qt_app, view.worker_runner, lambda: len(errors) == 1)
    assert not view.has_svg
    assert view.svg_bytes is None
    assert not view.export_svg_button.isEnabled()
    assert not view.export_png_button.isEnabled()
    assert "Graphviz" in view.error_banner.message_label.text()
    assert "GraphvizNotFoundError" in view.error_banner.detail_edit.toPlainText()


def test_petri_view_export_svg_and_png_produce_valid_files(qt_app, tmp_path):
    view = PetriView()
    assert view.set_svg_bytes(_SAMPLE_SVG, data_signature="sig-exp") is True

    svg_path = view.export_svg(tmp_path / "petri_model.svg")
    assert svg_path is not None
    assert svg_path.exists()
    written_svg = svg_path.read_bytes()
    assert written_svg == _SAMPLE_SVG

    png_path = view.export_png(tmp_path / "petri_model.png")
    assert png_path is not None
    assert png_path.exists()
    written_png = png_path.read_bytes()
    assert written_png.startswith(b"\x89PNG\r\n\x1a\n")

    image = QImage(str(png_path))
    assert not image.isNull()
    assert image.width() == 480  # 240 * default scale 2.0
    assert image.height() == 240


def test_export_helpers_clamp_large_png_and_reject_empty(qt_app, tmp_path):
    png_bytes = render_svg_to_png_bytes(
        _SAMPLE_SVG,
        scale=10.0,
        max_dimension=300,
    )
    image = QImage.fromData(png_bytes, "PNG")
    assert not image.isNull()
    assert max(image.width(), image.height()) == 300

    with pytest.raises(ValueError):
        export_svg_file(b"", tmp_path / "bad.svg")
    with pytest.raises(ValueError):
        export_png_file(b"not svg", tmp_path / "bad.png")

    view = PetriView()
    failed: list[str] = []
    view.export_failed.connect(failed.append)
    assert view.export_svg(tmp_path / "none.svg") is None
    assert view.export_png(tmp_path / "none.png") is None
    assert len(failed) == 2


@pytest.mark.skipif(not _HAS_DOT, reason="Graphviz 'dot' tidak terpasang di lingkungan uji")
def test_petri_view_end_to_end_real_graphviz(qt_app, tmp_path):
    view = PetriView()
    model = _make_stub_model(signature="sig-real")
    view.set_model(model)

    assert wait_until(qt_app, view.worker_runner, lambda: view.has_svg, timeout_ms=10000)
    assert view.svg_bytes is not None
    assert b"<svg" in view.svg_bytes.lower()

    svg_out = view.export_svg(tmp_path / "real.svg")
    png_out = view.export_png(tmp_path / "real.png")
    assert svg_out is not None and svg_out.exists()
    assert png_out is not None and png_out.exists()
    assert not QImage(str(png_out)).isNull()
