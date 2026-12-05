from __future__ import annotations

import ast
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from types import SimpleNamespace

import pytest
from pm4py.objects.petri_net.obj import Marking, PetriNet
from pm4py.objects.petri_net.utils import petri_utils

from bpic17.mining.render import (
    GRAPHVIZ_INSTALL_HINT,
    GraphvizNotFoundError,
    PetriRenderError,
    PetriRenderTimeoutError,
    build_petri_digraph,
    check_graphviz,
    format_marking,
    format_markings,
    format_petri_legend_text,
    get_petri_legend,
    render_petri_svg,
    summarize_petri_net,
)

_HAS_DOT = check_graphviz()[0]


def _make_sample_net() -> tuple[PetriNet, Marking, Marking]:
    """Build a small synthetic PM4Py Petri net with visible + silent transitions."""
    net = PetriNet("synthetic_demo")
    p_start = PetriNet.Place("source")
    p_mid = PetriNet.Place("p_mid")
    p_end = PetriNet.Place("sink")
    net.places.update({p_start, p_mid, p_end})

    t_reg = PetriNet.Transition("t_register", "Register")
    t_tau = PetriNet.Transition("t_silent", None)
    t_close = PetriNet.Transition("t_close", "Close")
    net.transitions.update({t_reg, t_tau, t_close})

    petri_utils.add_arc_from_to(p_start, t_reg, net)
    petri_utils.add_arc_from_to(t_reg, p_mid, net)
    petri_utils.add_arc_from_to(p_mid, t_tau, net)
    petri_utils.add_arc_from_to(t_tau, p_end, net)
    petri_utils.add_arc_from_to(p_mid, t_close, net)
    petri_utils.add_arc_from_to(t_close, p_end, net)

    im = Marking({p_start: 1})
    fm = Marking({p_end: 1})
    return net, im, fm


def test_render_module_does_not_import_pyside6():
    render_module = sys.modules["bpic17.mining.render"]
    source_path = render_module.__file__
    assert source_path is not None
    with open(source_path, encoding="utf-8") as fh:
        tree = ast.parse(fh.read(), filename=source_path)

    imported_modules: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported_modules.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported_modules.add(node.module)

    assert not any(
        mod == "PySide6" or mod.startswith("PySide6.")
        for mod in imported_modules
    )


def test_check_graphviz_missing_returns_windows_hint(monkeypatch):
    monkeypatch.setattr(shutil, "which", lambda _cmd: None)

    available, message = check_graphviz()

    assert available is False
    assert "Graphviz" in message
    assert "PATH" in message
    assert "Windows" in message


def test_check_graphviz_available_mocked(monkeypatch):
    monkeypatch.setattr(shutil, "which", lambda _cmd: r"C:\Graphviz\bin\dot.exe")
    monkeypatch.setattr(
        subprocess,
        "run",
        lambda *args, **kwargs: SimpleNamespace(
            returncode=0,
            stdout="",
            stderr="dot - graphviz version 12.1.0",
        ),
    )

    available, message = check_graphviz()

    assert available is True
    assert "graphviz" in message.lower()


def test_check_graphviz_handles_oserror_without_crashing(monkeypatch):
    monkeypatch.setattr(shutil, "which", lambda _cmd: r"C:\Graphviz\bin\dot.exe")

    def _boom(*args, **kwargs):
        raise OSError("permission denied")

    monkeypatch.setattr(subprocess, "run", _boom)

    available, message = check_graphviz()

    assert available is False
    assert "permission denied" in message
    assert "PATH" in message


def test_check_graphviz_handles_nonzero_exit(monkeypatch):
    monkeypatch.setattr(shutil, "which", lambda _cmd: r"C:\Graphviz\bin\dot.exe")
    monkeypatch.setattr(
        subprocess,
        "run",
        lambda *args, **kwargs: SimpleNamespace(
            returncode=1,
            stdout="",
            stderr="broken binary",
        ),
    )

    available, message = check_graphviz()

    assert available is False
    assert "broken binary" in message


def test_build_petri_digraph_contains_expected_pm4py_symbols():
    net, im, fm = _make_sample_net()

    gviz = build_petri_digraph(net, im, fm)
    source = gviz.source

    assert "Register" in source
    assert "Close" in source
    assert "fillcolor=black" in source  # silent transition
    assert "&#9679;" in source  # initial marking dot
    assert "&#9632;" in source  # final marking square
    assert "doublecircle" in source  # final marking double circle


def test_render_petri_svg_rejects_none_and_empty_net():
    with pytest.raises(ValueError, match="None"):
        render_petri_svg(None, None, None)

    empty = PetriNet("empty")
    with pytest.raises(ValueError, match="kosong"):
        render_petri_svg(empty, Marking(), Marking())

    with pytest.raises(ValueError, match="tidak valid"):
        render_petri_svg(object(), None, None)


def test_render_petri_svg_missing_graphviz_raises_clear_error(monkeypatch):
    net, im, fm = _make_sample_net()
    monkeypatch.setattr(shutil, "which", lambda _cmd: None)

    with pytest.raises(GraphvizNotFoundError) as exc_info:
        render_petri_svg(net, im, fm)

    assert "Graphviz" in str(exc_info.value)
    assert "PATH" in str(exc_info.value)


def test_render_petri_svg_mocked_subprocess_returns_svg_bytes(monkeypatch):
    net, im, fm = _make_sample_net()
    fake_svg = (
        b'<?xml version="1.0" encoding="UTF-8"?>'
        b'<svg xmlns="http://www.w3.org/2000/svg" width="120" height="60">'
        b"<g><title>Register</title></g></svg>"
    )

    monkeypatch.setattr(shutil, "which", lambda _cmd: r"C:\Graphviz\bin\dot.exe")

    def _fake_run(cmd, *args, **kwargs):
        if "-V" in cmd:
            return SimpleNamespace(returncode=0, stdout="", stderr="dot - graphviz 12")
        assert "-Tsvg" in cmd
        return SimpleNamespace(returncode=0, stdout=fake_svg, stderr=b"")

    monkeypatch.setattr(subprocess, "run", _fake_run)

    result = render_petri_svg(net, im, fm)

    assert isinstance(result, bytes)
    assert result.startswith(b"<?xml")
    assert b"<svg" in result


def test_render_petri_svg_timeout_raises_timeout_error(monkeypatch):
    net, im, fm = _make_sample_net()
    monkeypatch.setattr(shutil, "which", lambda _cmd: r"C:\Graphviz\bin\dot.exe")

    def _fake_run(cmd, *args, **kwargs):
        if "-V" in cmd:
            return SimpleNamespace(returncode=0, stdout="", stderr="dot - graphviz 12")
        raise subprocess.TimeoutExpired(cmd=cmd, timeout=1.0)

    monkeypatch.setattr(subprocess, "run", _fake_run)

    with pytest.raises(PetriRenderTimeoutError, match="batas waktu"):
        render_petri_svg(net, im, fm, timeout_seconds=1.0)


def test_render_petri_svg_nonzero_exit_raises_render_error(monkeypatch):
    net, im, fm = _make_sample_net()
    monkeypatch.setattr(shutil, "which", lambda _cmd: r"C:\Graphviz\bin\dot.exe")

    def _fake_run(cmd, *args, **kwargs):
        if "-V" in cmd:
            return SimpleNamespace(returncode=0, stdout="", stderr="dot - graphviz 12")
        return SimpleNamespace(returncode=2, stdout=b"", stderr=b"syntax error in dot")

    monkeypatch.setattr(subprocess, "run", _fake_run)

    with pytest.raises(PetriRenderError, match="syntax error in dot"):
        render_petri_svg(net, im, fm)


@pytest.mark.skipif(not _HAS_DOT, reason="Graphviz 'dot' tidak terpasang di lingkungan uji")
def test_render_petri_svg_real_graphviz_output():
    net, im, fm = _make_sample_net()

    svg_bytes = render_petri_svg(net, im, fm)

    assert isinstance(svg_bytes, bytes)
    stripped = svg_bytes.lstrip()
    assert stripped.startswith((b"<?xml", b"<svg"))

    root = ET.fromstring(svg_bytes)
    assert root.tag.endswith("svg")

    svg_text = svg_bytes.decode("utf-8", errors="replace")
    assert "Register" in svg_text
    assert "Close" in svg_text

    # Each place and transition becomes a Graphviz node <g class="node">
    node_groups = [
        elem
        for elem in root.iter()
        if elem.tag.endswith("g") and elem.attrib.get("class") == "node"
    ]
    expected_nodes = len(net.places) + len(net.transitions)
    assert len(node_groups) == expected_nodes


@pytest.mark.skipif(not _HAS_DOT, reason="Graphviz 'dot' tidak terpasang di lingkungan uji")
def test_check_graphviz_real_available():
    available, info = check_graphviz()
    assert available is True
    assert info


def test_format_marking_and_summary_and_legend():
    net, im, fm = _make_sample_net()

    assert format_marking(None).startswith("Kosong")
    assert format_marking(Marking()).startswith("Kosong")
    assert format_marking(im) == "source: 1"
    assert format_marking(fm) == "sink: 1"

    p_b = PetriNet.Place("p_b")
    p_a = PetriNet.Place("p_a")
    assert format_marking(Marking({p_b: 2, p_a: 1})) == "p_a: 1, p_b: 2"

    im_text, fm_text = format_markings(im, fm)
    assert im_text == "source: 1"
    assert fm_text == "sink: 1"

    stats = summarize_petri_net(net, im, fm)
    assert stats["n_places"] == 3
    assert stats["n_transitions"] == 3
    assert stats["n_visible_transitions"] == 2
    assert stats["n_silent_transitions"] == 1
    assert stats["n_arcs"] == 6
    assert stats["n_initial_tokens"] == 1
    assert stats["n_final_tokens"] == 1

    legend = get_petri_legend()
    kinds = {item["kind"] for item in legend}
    assert {
        "initial_place",
        "final_place",
        "place",
        "transition",
        "silent_transition",
        "arc",
    }.issubset(kinds)
    symbols = [item["symbol"] for item in legend]
    assert len(symbols) == len(set(symbols))
    by_kind = {item["kind"]: item for item in legend}
    assert by_kind["silent_transition"]["symbol"] != by_kind["final_place"]["symbol"]
    assert by_kind["silent_transition"]["symbol"] == "▬"
    legend_text = format_petri_legend_text()
    assert "Place Awal" in legend_text
    assert "▬ Transisi Silent (τ)" in legend_text
    assert GRAPHVIZ_INSTALL_HINT
