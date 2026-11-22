from __future__ import annotations

import pytest

pytest.importorskip("PySide6")

from bpic17.gui.main_window import MainWindow
from bpic17.gui.panels.about_panel import AboutPanel, _get_version


def test_about_panel_renders(qt_app):
    panel = AboutPanel()

    assert panel.python_label.text() != ""
    assert panel.pyside6_label.text() != ""
    assert panel.pandas_label.text() != ""
    assert panel.pm4py_label.text() != ""


def test_about_panel_fallback_on_unknown_module():
    assert _get_version("non_existent_module_xyz_123") == "Tidak diketahui"


def test_about_panel_main_window_integration(qt_app):
    window = MainWindow()
    assert hasattr(window, "about_panel")
    assert isinstance(window.about_panel, AboutPanel)
    window.close()
