"""Graphviz/PM4Py Petri net SVG rendering, marking formatting, and symbol legend.

This module is intentionally GUI-free (no PySide6 imports) so it can be tested
independently and executed safely inside the application's ``AnalysisWorker``
thread.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from collections.abc import Mapping
from typing import Any

from pm4py.visualization.petri_net import visualizer as pn_visualizer
from pm4py.visualization.petri_net.variants import wo_decoration

DEFAULT_RENDER_TIMEOUT_SECONDS: float = 60.0
_CHECK_TIMEOUT_SECONDS: float = 5.0

GRAPHVIZ_INSTALL_HINT = (
    "Program 'dot' (Graphviz) tidak ditemukan di PATH.\n"
    "Cara memasang Graphviz di Windows:\n"
    "1. Unduh installer dari https://graphviz.org/download/ "
    "atau jalankan: winget install Graphviz.Graphviz\n"
    "2. Saat instalasi, centang opsi 'Add Graphviz to the system PATH', "
    "atau tambahkan folder 'C:\\Program Files\\Graphviz\\bin' ke "
    "Environment Variables -> Path.\n"
    "3. Tutup lalu buka kembali aplikasi ini."
)

# Legend entries verified directly against PM4Py 2.7.x
# ``pm4py.visualization.petri_net.common.visualize.graphviz_visualization``
# DOT output (initial place: white circle with black dot ● or token count;
# final place: white doublecircle with black square ■; regular place: empty
# white circle; visible transition: white box with activity label;
# silent/tau transition: solid black box without label; arc: directed arrow).
PETRI_LEGEND: tuple[dict[str, str], ...] = (
    {
        "kind": "initial_place",
        "symbol": "●",
        "label": "Place Awal (Initial Marking)",
        "description": (
            "Lingkaran putih dengan titik hitam (●) atau angka jumlah token "
            "bila lebih dari 1."
        ),
    },
    {
        "kind": "final_place",
        "symbol": "■",
        "label": "Place Akhir (Final Marking)",
        "description": "Lingkaran ganda putih dengan kotak hitam (■).",
    },
    {
        "kind": "place",
        "symbol": "○",
        "label": "Place",
        "description": "Lingkaran putih kosong yang merepresentasikan kondisi/state.",
    },
    {
        "kind": "transition",
        "symbol": "▢",
        "label": "Transisi Aktivitas",
        "description": "Persegi panjang putih berisi label nama aktivitas.",
    },
    {
        "kind": "silent_transition",
        "symbol": "▬",
        "label": "Transisi Silent (τ)",
        "description": (
            "Persegi panjang hitam pekat tanpa label untuk perpindahan "
            "internal (invisible transition)."
        ),
    },
    {
        "kind": "arc",
        "symbol": "→",
        "label": "Arc",
        "description": (
            "Garis berpanah yang menghubungkan place dan transisi "
            "(menampilkan bobot bila ada arc berbobot ≠ 1)."
        ),
    },
)


class PetriRenderError(RuntimeError):
    """Base error raised when rendering a Petri net fails."""


class GraphvizNotFoundError(PetriRenderError):
    """Raised when the Graphviz ``dot`` executable is unavailable."""


class PetriRenderTimeoutError(PetriRenderError):
    """Raised when Graphviz takes longer than the configured timeout."""


def _subprocess_kwargs() -> dict[str, Any]:
    kwargs: dict[str, Any] = {}
    if sys.platform == "win32" and hasattr(subprocess, "CREATE_NO_WINDOW"):
        kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
    return kwargs


def check_graphviz() -> tuple[bool, str]:
    """Check whether Graphviz's ``dot`` executable is available and runnable.

    Returns ``(True, version_or_info)`` when ``dot -V`` succeeds, or
    ``(False, guidance_message)`` with clear Windows installation instructions.
    Never raises.
    """
    dot_path = shutil.which("dot")
    if not dot_path:
        return False, GRAPHVIZ_INSTALL_HINT

    try:
        completed = subprocess.run(
            [dot_path, "-V"],
            capture_output=True,
            text=True,
            timeout=_CHECK_TIMEOUT_SECONDS,
            check=False,
            **_subprocess_kwargs(),
        )
    except subprocess.TimeoutExpired:
        return (
            False,
            f"Program 'dot' di '{dot_path}' tidak merespons dalam "
            f"{_CHECK_TIMEOUT_SECONDS:.0f} detik.\n{GRAPHVIZ_INSTALL_HINT}",
        )
    except OSError as exc:
        return (
            False,
            f"Program 'dot' di '{dot_path}' tidak dapat dijalankan: {exc}.\n"
            f"{GRAPHVIZ_INSTALL_HINT}",
        )

    output = (completed.stderr or completed.stdout or "").strip()
    if completed.returncode != 0:
        detail = output or f"kode keluar {completed.returncode}"
        return (
            False,
            f"Program 'dot' gagal dijalankan ({detail}).\n"
            f"{GRAPHVIZ_INSTALL_HINT}",
        )

    return True, output or f"Graphviz dot tersedia di {dot_path}"


def _validate_petri_net(net: Any) -> None:
    if net is None:
        raise ValueError("Model Petri net tidak tersedia (None).")

    places = getattr(net, "places", None)
    transitions = getattr(net, "transitions", None)
    if places is None or transitions is None:
        raise ValueError(
            "Objek model tidak valid: bukan PetriNet PM4Py yang memiliki "
            "atribut 'places' dan 'transitions'."
        )

    if len(places) == 0 and len(transitions) == 0:
        raise ValueError(
            "Petri net kosong (tidak memiliki place maupun transition)."
        )


def build_petri_digraph(
    net: Any,
    im: Any = None,
    fm: Any = None,
) -> Any:
    """Build a Graphviz ``Digraph`` for ``net`` using PM4Py's visualizer.

    Does not invoke ``dot`` or open any external viewer.
    """
    _validate_petri_net(net)
    parameters = {wo_decoration.Parameters.FORMAT: "svg"}
    return pn_visualizer.apply(
        net,
        initial_marking=im,
        final_marking=fm,
        parameters=parameters,
    )


def render_petri_svg(
    net: Any,
    im: Any,
    fm: Any,
    *,
    timeout_seconds: float | None = DEFAULT_RENDER_TIMEOUT_SECONDS,
) -> bytes:
    """Render a PM4Py Petri net with initial/final markings to SVG bytes.

    Uses ``pm4py.visualization.petri_net.visualizer.apply`` to generate the
    DOT representation and invokes Graphviz ``dot -Tsvg`` directly without
    opening any external viewer.
    """
    _validate_petri_net(net)

    available, message = check_graphviz()
    if not available:
        raise GraphvizNotFoundError(message)

    dot_path = shutil.which("dot")
    if not dot_path:
        raise GraphvizNotFoundError(GRAPHVIZ_INSTALL_HINT)

    try:
        gviz = build_petri_digraph(net, im, fm)
    except ValueError:
        raise
    except Exception as exc:
        raise PetriRenderError(
            f"Gagal membangun graf Petri net dengan PM4Py: {exc}"
        ) from exc

    dot_source = getattr(gviz, "source", "")
    if not isinstance(dot_source, str) or not dot_source.strip():
        raise PetriRenderError(
            "PM4Py tidak menghasilkan sumber DOT yang valid untuk Petri net."
        )

    try:
        completed = subprocess.run(
            [dot_path, "-Tsvg"],
            input=dot_source.encode("utf-8"),
            capture_output=True,
            timeout=timeout_seconds,
            check=False,
            **_subprocess_kwargs(),
        )
    except subprocess.TimeoutExpired as exc:
        timeout_desc = (
            f"{timeout_seconds:.0f} detik"
            if timeout_seconds is not None
            else "batas waktu"
        )
        raise PetriRenderTimeoutError(
            f"Render Petri net melebihi batas waktu ({timeout_desc}). "
            "Model mungkin terlalu besar atau kompleks (mis. Alpha Miner "
            "pada log dengan banyak aktivitas). Coba filter event log "
            "terlebih dahulu atau gunakan Inductive Miner."
        ) from exc
    except FileNotFoundError as exc:
        raise GraphvizNotFoundError(GRAPHVIZ_INSTALL_HINT) from exc
    except OSError as exc:
        raise PetriRenderError(
            f"Gagal menjalankan Graphviz 'dot': {exc}"
        ) from exc

    if completed.returncode != 0:
        stderr_text = completed.stderr.decode("utf-8", errors="replace").strip()
        detail = stderr_text or f"kode keluar {completed.returncode}"
        raise PetriRenderError(
            f"Graphviz 'dot' gagal merender SVG: {detail}"
        )

    svg_bytes = completed.stdout
    if not svg_bytes or b"<svg" not in svg_bytes.lower():
        raise PetriRenderError(
            "Graphviz tidak menghasilkan konten SVG yang valid."
        )

    return svg_bytes


def format_marking(marking: Any) -> str:
    """Format a PM4Py ``Marking`` (mapping Place -> token count) as text."""
    if marking is None:
        return "Kosong (tidak ada token)"

    items: list[tuple[str, int]] = []
    if isinstance(marking, Mapping):
        raw_items = marking.items()
    elif hasattr(marking, "items"):
        raw_items = marking.items()
    else:
        return str(marking)

    for place, count in raw_items:
        try:
            token_count = int(count)
        except (TypeError, ValueError):
            token_count = 1
        if token_count <= 0:
            continue
        name = getattr(place, "name", None)
        place_label = str(name) if name is not None else str(place)
        items.append((place_label, token_count))

    if not items:
        return "Kosong (tidak ada token)"

    items.sort(key=lambda pair: pair[0])
    return ", ".join(f"{name}: {count}" for name, count in items)


def format_markings(im: Any, fm: Any) -> tuple[str, str]:
    """Return formatted ``(initial_marking_text, final_marking_text)``."""
    return format_marking(im), format_marking(fm)


def summarize_petri_net(
    net: Any,
    im: Any = None,
    fm: Any = None,
) -> dict[str, int]:
    """Return basic element counts for a PM4Py ``PetriNet``."""
    if net is None:
        return {
            "n_places": 0,
            "n_transitions": 0,
            "n_visible_transitions": 0,
            "n_silent_transitions": 0,
            "n_arcs": 0,
            "n_initial_tokens": 0,
            "n_final_tokens": 0,
        }

    places = getattr(net, "places", ()) or ()
    transitions = getattr(net, "transitions", ()) or ()
    arcs = getattr(net, "arcs", ()) or ()

    silent = sum(1 for t in transitions if getattr(t, "label", None) is None)
    visible = len(transitions) - silent

    def _sum_tokens(marking: Any) -> int:
        if marking is None or not hasattr(marking, "values"):
            return 0
        total = 0
        for value in marking.values():
            try:
                count = int(value)
            except (TypeError, ValueError):
                continue
            if count > 0:
                total += count
        return total

    return {
        "n_places": len(places),
        "n_transitions": len(transitions),
        "n_visible_transitions": visible,
        "n_silent_transitions": silent,
        "n_arcs": len(arcs),
        "n_initial_tokens": _sum_tokens(im),
        "n_final_tokens": _sum_tokens(fm),
    }


def get_petri_legend() -> list[dict[str, str]]:
    """Return a copy of the PM4Py Petri net symbol legend entries."""
    return [dict(entry) for entry in PETRI_LEGEND]


def format_petri_legend_text() -> str:
    """Return a human-readable multiline legend matching PM4Py SVG output."""
    return "\n".join(
        f"{item['symbol']} {item['label']}: {item['description']}"
        for item in PETRI_LEGEND
    )


__all__ = [
    "DEFAULT_RENDER_TIMEOUT_SECONDS",
    "GRAPHVIZ_INSTALL_HINT",
    "GraphvizNotFoundError",
    "PETRI_LEGEND",
    "PetriRenderError",
    "PetriRenderTimeoutError",
    "build_petri_digraph",
    "check_graphviz",
    "format_marking",
    "format_markings",
    "format_petri_legend_text",
    "get_petri_legend",
    "render_petri_svg",
    "summarize_petri_net",
]
