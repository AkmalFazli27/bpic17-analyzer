from __future__ import annotations

import importlib
import sys

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)


def _get_version(module_name: str) -> str:
    """Safely get package version with graceful fallbacks."""
    try:
        mod = importlib.import_module(module_name)
        if hasattr(mod, "__version__"):
            return str(mod.__version__)
    except Exception:
        pass
    try:
        import importlib.metadata
        return importlib.metadata.version(module_name)
    except Exception:
        return "Tidak diketahui"


def _make_tech_card(name: str, version: str, parent: QWidget) -> QWidget:
    """Create a small tech-stack card."""
    card = QWidget(parent)
    card.setStyleSheet(
        "QWidget { background: #FFFFFF; border: 1px solid #E2E8F0;"
        " border-radius: 8px; }"
    )
    layout = QVBoxLayout(card)
    layout.setContentsMargins(14, 10, 14, 10)
    layout.setSpacing(2)

    name_lbl = QLabel(name, card)
    name_lbl.setStyleSheet("font-size: 9.5pt; font-weight: 700; color: #172033; border: none;")
    layout.addWidget(name_lbl)

    ver_lbl = QLabel(version, card)
    ver_lbl.setStyleSheet("font-size: 8.5pt; color: #64748B; border: none;")
    layout.addWidget(ver_lbl)

    return card


class AboutPanel(QWidget):
    """Panel displaying application information, purpose, and environment versions."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 18, 24, 18)
        layout.setSpacing(14)

        # Header
        title = QLabel("Tentang BPIC17 Analyzer", self)
        title.setStyleSheet("font-size: 14pt; font-weight: 700; color: #172033;")
        layout.addWidget(title)

        app_desc = QLabel(
            "BPIC17 Analyzer Desktop adalah aplikasi proses mining berbasis Python dan PySide6 "
            "untuk menganalisis event log BPI Challenge 2017 (.xes / .xes.gz). "
            "Aplikasi ini menyediakan evaluasi dinamis untuk latihan proses mining "
            "(Exercise 11.7 A-E, 11.15, 11.18, 11.22), eksplorasi detail trace case, "
            "dan ekspor hasil analisis ke CSV.",
            self,
        )
        app_desc.setWordWrap(True)
        app_desc.setStyleSheet("font-size: 9.5pt; color: #64748B;")
        layout.addWidget(app_desc)

        # Tech stack group
        tech_group = QGroupBox("Informasi Lingkungan & Dependensi", self)
        tech_group.setObjectName("envGroup")
        tech_layout = QVBoxLayout(tech_group)
        tech_layout.setContentsMargins(12, 10, 12, 12)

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
        tech_layout.addLayout(cards_row)
        layout.addWidget(tech_group)

        # Analysis Coverage group
        spec_group = QGroupBox("Cakupan Analisis", self)
        spec_group.setObjectName("specGroup")
        spec_layout = QVBoxLayout(spec_group)
        spec_layout.setContentsMargins(14, 10, 14, 12)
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
            dot.setStyleSheet("color: #2563EB; font-weight: 700; border: none;")
            dot.setFixedWidth(12)
            row.addWidget(dot)
            text_lbl = QLabel(f"<b>{ex}</b>: {detail}", spec_group)
            text_lbl.setWordWrap(True)
            text_lbl.setStyleSheet("font-size: 9pt; color: #172033; border: none;")
            row.addWidget(text_lbl, 1)
            spec_layout.addLayout(row)

        layout.addWidget(spec_group)
        layout.addStretch(1)
