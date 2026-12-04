from __future__ import annotations

import importlib
import importlib.metadata
import sys

from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from bpic17.gui.style import APP_DESCRIPTION, APP_NAME, APP_TAGLINE
from bpic17.gui.widgets.page_header import PageHeader
from bpic17.gui.widgets.section_card import SectionCard


def _get_version(module_name: str) -> str:
    """Safely get package version with graceful fallbacks."""
    try:
        mod = importlib.import_module(module_name)
        if hasattr(mod, "__version__"):
            return str(mod.__version__)
    except Exception:
        pass
    try:
        return importlib.metadata.version(module_name)
    except Exception:
        return "Tidak diketahui"


def _make_tech_card(name: str, version: str, parent: QWidget) -> QWidget:
    """Create a small tech-stack card."""
    card = QWidget(parent)
    card.setObjectName("statCard")
    layout = QVBoxLayout(card)
    layout.setContentsMargins(14, 12, 14, 12)
    layout.setSpacing(2)

    name_lbl = QLabel(name, card)
    name_lbl.setObjectName("statLabel")
    layout.addWidget(name_lbl)

    ver_lbl = QLabel(version, card)
    ver_lbl.setObjectName("valueText")
    ver_lbl.setWordWrap(True)
    layout.addWidget(ver_lbl)

    return card


class AboutPanel(QWidget):
    """Panel displaying application information, purpose, and environment versions."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(16)

        self.header = PageHeader(
            f"Tentang {APP_NAME}",
            f"{APP_TAGLINE}. {APP_DESCRIPTION}",
            self,
        )
        layout.addWidget(self.header)

        tech_group = SectionCard(
            "Informasi Lingkungan & Dependensi",
            "Versi runtime yang digunakan aplikasi ini.",
            self,
        )
        tech_group.setObjectName("envGroup")

        python_ver = sys.version.split()[0]
        pyside6_ver = _get_version("PySide6")
        pandas_ver = _get_version("pandas")
        pm4py_ver = _get_version("pm4py")

        cards_row = QHBoxLayout()
        cards_row.setSpacing(10)

        card_py = _make_tech_card("Python", python_ver, tech_group)
        card_qt = _make_tech_card("PySide6", pyside6_ver, tech_group)
        card_pd = _make_tech_card("pandas", pandas_ver, tech_group)
        card_pm = _make_tech_card("PM4Py", pm4py_ver, tech_group)

        self.python_label = card_py.findChildren(QLabel)[1]
        self.python_label.setObjectName("aboutPythonVer")
        self.pyside6_label = card_qt.findChildren(QLabel)[1]
        self.pyside6_label.setObjectName("aboutPySide6Ver")
        self.pandas_label = card_pd.findChildren(QLabel)[1]
        self.pandas_label.setObjectName("aboutPandasVer")
        self.pm4py_label = card_pm.findChildren(QLabel)[1]
        self.pm4py_label.setObjectName("aboutPm4pyVer")

        cards_row.addWidget(card_py)
        cards_row.addWidget(card_qt)
        cards_row.addWidget(card_pd)
        cards_row.addWidget(card_pm)
        tech_group.add_layout(cards_row)
        layout.addWidget(tech_group)

        spec_group = SectionCard(
            "Cakupan Analisis",
            "Aturan yang tersedia pada studi kasus BPIC17.",
            self,
        )
        spec_group.setObjectName("specGroup")
        spec_layout = spec_group.body_layout
        spec_layout.setSpacing(4)

        items = [
            ("Exercise 11.7 A", "Total unique case pada log aktif"),
            ("Exercise 11.7 B", "Rata-rata cycle time seluruh case (hari)"),
            ("Exercise 11.7 C", "Filter contains 'O_Accepted'"),
            ("Exercise 11.7 D", "Filter contains 'O_Refused'"),
            ("Exercise 11.7 E", "Filter endpoint 'O_Cancelled'"),
            ("Exercise 11.15", "≥ 2 complete occurrence 'W_Assess Potential Fraud'"),
            ("Exercise 11.18", "≥ 2 complete occurrence oleh resource identik"),
            ("Exercise 11.22", "'O_Cancelled' eventually followed by 'O_Accepted'"),
        ]

        for ex, detail in items:
            row = QHBoxLayout()
            row.setSpacing(8)
            dot = QLabel("•", spec_group)
            dot.setObjectName("valueText")
            dot.setFixedWidth(12)
            row.addWidget(dot)
            text_lbl = QLabel(f"<b>{ex}</b>: {detail}", spec_group)
            text_lbl.setWordWrap(True)
            text_lbl.setObjectName("mutedText")
            row.addWidget(text_lbl, 1)
            spec_layout.addLayout(row)

        layout.addWidget(spec_group)
        layout.addStretch(1)
