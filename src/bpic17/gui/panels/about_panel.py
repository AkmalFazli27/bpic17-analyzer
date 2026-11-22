from __future__ import annotations

import importlib
import sys

from PySide6.QtWidgets import (
    QFormLayout,
    QGroupBox,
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


class AboutPanel(QWidget):
    """Panel displaying application information, purpose, and environment versions."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)

        title = QLabel("Tentang BPIC17 Analyzer", self)
        title_font = title.font()
        title_font.setPointSize(title_font.pointSize() + 4)
        title_font.setBold(True)
        title.setFont(title_font)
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
        layout.addWidget(app_desc)

        # Environment Info Group
        env_group = QGroupBox("Informasi Lingkungan & Dependensi", self)
        env_group.setObjectName("envGroup")
        env_form = QFormLayout(env_group)

        python_ver = sys.version.split()[0]
        pyside6_ver = _get_version("PySide6")
        pandas_ver = _get_version("pandas")
        pm4py_ver = _get_version("pm4py")

        self.python_label = QLabel(python_ver, env_group)
        self.python_label.setObjectName("aboutPythonVer")
        self.pyside6_label = QLabel(pyside6_ver, env_group)
        self.pyside6_label.setObjectName("aboutPySide6Ver")
        self.pandas_label = QLabel(pandas_ver, env_group)
        self.pandas_label.setObjectName("aboutPandasVer")
        self.pm4py_label = QLabel(pm4py_ver, env_group)
        self.pm4py_label.setObjectName("aboutPm4pyVer")

        env_form.addRow("Python:", self.python_label)
        env_form.addRow("PySide6:", self.pyside6_label)
        env_form.addRow("pandas:", self.pandas_label)
        env_form.addRow("PM4Py:", self.pm4py_label)
        layout.addWidget(env_group)

        # Specifications Group
        spec_group = QGroupBox("Cakupan Analisis", self)
        spec_group.setObjectName("specGroup")
        spec_layout = QVBoxLayout(spec_group)

        spec_text = QLabel(
            "• Exercise 11.7 A: Total unique case pada log aktif\n"
            "• Exercise 11.7 B: Rata-rata cycle time seluruh case (hari)\n"
            "• Exercise 11.7 C: Filter contains 'O_Accepted'\n"
            "• Exercise 11.7 D: Filter contains 'O_Refused'\n"
            "• Exercise 11.7 E: Filter endpoint 'O_Cancelled'\n"
            "• Exercise 11.15: ≥ 2 complete occurrence 'W_Assess Potential Fraud'\n"
            "• Exercise 11.18: ≥ 2 complete occurrence oleh resource identik\n"
            "• Exercise 11.22: 'O_Cancelled' eventually followed by 'O_Accepted'",
            spec_group,
        )
        spec_text.setWordWrap(True)
        spec_layout.addWidget(spec_text)
        layout.addWidget(spec_group)

        layout.addStretch(1)
