from __future__ import annotations

import pandas as pd
import pm4py  # noqa: F401
import pytest

pytest.importorskip("PySide6")

from PySide6.QtCore import Qt

from bpic17.gui import dataset_io
from bpic17.gui.main_window import MainWindow
from bpic17.gui.state import AppState, DatasetStatus
from bpic17.gui.style import current_theme
from bpic17.models import LogInfo
from tests.gui_helpers import wait_until
from tests.helpers import make_log

SIDEBAR_PAGE_LABELS = [
    "Dataset",
    "Statistik",
    "Case",
    "Varian",
    "Process Discovery",
    "Exercise 11.7",
    "Exercise 11.15",
    "Exercise 11.18",
    "Exercise 11.22",
    "Export",
    "About",
]

PAGE_LABELS = [*SIDEBAR_PAGE_LABELS, "Filter"]

NAV_GROUP_HEADERS = [
    "DATA",
    "ANALISIS",
    "STUDI KASUS BPIC17",
    "LAINNYA",
]

NAV_DISABLED: list[str] = []


def _log_info(df: pd.DataFrame, file_name: str = "sample.xes") -> LogInfo:
    return LogInfo(
        file_name=file_name,
        status="valid",
        n_cases=int(df["case:concept:name"].nunique()),
        n_events=len(df),
        attributes=list(df.columns),
    )


def _sample_log() -> pd.DataFrame:
    return make_log(
        [
            {"case": "C1", "activity": "A", "timestamp": "2020-01-01"},
            {"case": "C1", "activity": "B", "timestamp": "2020-01-02"},
            {"case": "C2", "activity": "A", "timestamp": "2020-01-01"},
        ]
    )


def test_main_window_navigation_and_menus(qt_app):
    window = MainWindow()

    assert window.windowTitle() == "Process Miner"
    assert window.size().width() == 1200
    assert window.size().height() == 800
    assert window.navigation_list.count() == (
        len(SIDEBAR_PAGE_LABELS) + len(NAV_GROUP_HEADERS) + len(NAV_DISABLED)
    )
    assert window.page_stack.count() == len(PAGE_LABELS)
    assert set(window.pages) == set(PAGE_LABELS)

    headers = [
        window.navigation_list.item(index).text()
        for index in range(window.navigation_list.count())
        if window.navigation_list.item(index).text() in NAV_GROUP_HEADERS
    ]
    assert headers == NAV_GROUP_HEADERS

    for label in SIDEBAR_PAGE_LABELS:
        window.show_page(label)
        assert window.page_stack.currentWidget() is window.pages[label]
        assert window.navigation_list.currentItem().data(
            Qt.ItemDataRole.UserRole
        ) == label

    window.show_page("Filter")
    assert window.page_stack.currentWidget() is window.pages["Filter"]

    # Alias lama "Peta Proses" tetap mengarah ke halaman Process Discovery
    window.show_page("Peta Proses")
    assert window.page_stack.currentWidget() is window.discovery_panel
    assert "Process Discovery" in window.page_actions
    assert window.page_actions["Process Discovery"].isEnabled()

    window.discovery_panel.dataset_requested.emit()
    assert window.page_stack.currentWidget() is window.dataset_panel

    assert "Buka" in window.open_action.text()
    assert "Keluar" in window.exit_action.text()
    window.close()


def test_main_window_uses_shared_state(qt_app):
    state = AppState()
    window = MainWindow(state=state)
    df = _sample_log()
    info = _log_info(df)

    assert window.state is state

    state.set_dataset(df, info, message="Dataset siap.")

    assert "sample.xes" in window.dataset_label.full_text()
    assert "2" in window.counts_label.text()
    assert "3" in window.counts_label.text()
    assert window.status_message_label.text() == "Dataset siap."
    assert wait_until(
        qt_app,
        window.worker_runner,
        lambda: state.overview is not None,
    )
    assert window.overview_panel.cases_value.text() == "2"
    window.close()


def test_main_window_status_on_loading_and_error(qt_app):
    window = MainWindow()

    window.state.set_dataset_status(DatasetStatus.LOADING, "Memuat...")

    assert "Memuat" in window.status_message_label.text()
    assert not window.open_action.isEnabled()

    window.state.set_dataset_status(DatasetStatus.ERROR, "Gagal.")

    assert window.status_message_label.text() == "Gagal."
    assert window.open_action.isEnabled()
    window.close()


def test_load_dataset_updates_state(qt_app, monkeypatch):
    window = MainWindow()
    df = _sample_log()
    info = _log_info(df)

    def fake_loader(path, progress_cb=None):
        if progress_cb is not None:
            progress_cb(100)
        return df, info

    monkeypatch.setattr(dataset_io, "load_dataset_file", fake_loader)

    window.load_dataset("fake.xes")

    assert wait_until(
        qt_app,
        window.worker_runner,
        lambda: (
            window.state.dataset_status is DatasetStatus.READY
            and window.state.overview is not None
        ),
    )

    assert window.state.log_info is info
    assert window.state.df is df
    assert "sample.xes" in window.dataset_label.full_text()
    assert window.dataset_panel.cases_value.text() == "2"
    assert window.dataset_panel.events_value.text() == "3"
    window.close()


def test_failed_reimport_preserves_previous_dataset(qt_app, monkeypatch):
    state = AppState()
    window = MainWindow(state=state)
    df = _sample_log()
    info = _log_info(df)
    state.set_dataset(df, info)

    assert wait_until(
        qt_app,
        window.worker_runner,
        lambda: state.overview is not None,
    )
    previous_overview = state.overview

    def failing_loader(path, progress_cb=None):
        raise ValueError("file rusak")

    monkeypatch.setattr(dataset_io, "load_dataset_file", failing_loader)

    window.load_dataset("bad.xes")

    assert wait_until(
        qt_app,
        window.worker_runner,
        lambda: state.dataset_status is DatasetStatus.READY,
    )
    assert state.df is df
    assert state.log_info is info
    assert state.overview is previous_overview
    assert "file rusak" in window.dataset_panel.last_error
    assert "file rusak" in window.status_message_label.text()
    window.close()


def test_main_window_top_bar_drawer_and_theme(qt_app):
    window = MainWindow()
    df = _sample_log()
    info = _log_info(df)
    window.state.set_dataset(df, info, message="Dataset siap.")
    qt_app.processEvents()

    assert window.top_bar.dataset_chip.name_label.full_text() == "sample.xes"
    assert "2 case" in window.counts_label.text()
    assert "3 event" in window.counts_label.text()
    assert window.top_bar.filter_button.badge.isHidden()

    window.top_bar.filter_button.click()
    assert window.filter_drawer.is_open()
    window.filter_drawer.hide_drawer()

    try:
        assert current_theme() == "light"
        assert not window.top_bar.theme_button.icon().isNull()
        assert window.top_bar.theme_button.toolTip() == "Ganti ke tema gelap"
        window.top_bar.theme_button.click()
        assert current_theme() == "dark"
        assert window.top_bar.theme_button.toolTip() == "Ganti ke tema terang"
        window.top_bar.theme_button.click()
        assert current_theme() == "light"
        assert window.top_bar.theme_button.toolTip() == "Ganti ke tema gelap"
    finally:
        window._toggle_theme() if current_theme() == "dark" else None
        window.close()
