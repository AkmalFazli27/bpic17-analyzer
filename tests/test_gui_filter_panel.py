"""Integration and unit tests for FilterPanel and its connection with AppState."""
from __future__ import annotations

import pandas as pd
import pytest

pytest.importorskip("PySide6")

from bpic17 import config
from bpic17.filters import AttributeFilter, FilterEngine
from bpic17.gui.main_window import MainWindow
from bpic17.gui.panels.filter_panel import FilterPanel
from bpic17.gui.state import AppState
from bpic17.gui.workers import WorkerRunner
from bpic17.models import LogInfo
from tests.gui_helpers import wait_until
from tests.helpers import make_log


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_df() -> pd.DataFrame:
    return make_log(
        [
            {"case": "A", "activity": "W_Call",    "timestamp": "2020-01-01"},
            {"case": "A", "activity": "O_Accepted", "timestamp": "2020-01-02"},
            {"case": "A", "activity": "W_Complete", "timestamp": "2020-01-05"},
            {"case": "B", "activity": "W_Call",    "timestamp": "2020-01-03"},
            {"case": "B", "activity": "O_Refused",  "timestamp": "2020-01-04"},
        ]
    )


def _make_info(df: pd.DataFrame) -> LogInfo:
    return LogInfo(
        file_name="sample.xes",
        status="valid",
        n_cases=int(df[config.CASE_ID].nunique()),
        n_events=len(df),
        attributes=list(df.columns),
    )


# ---------------------------------------------------------------------------
# Tests: FilterPanel standalone
# ---------------------------------------------------------------------------


class TestFilterPanelInit:
    def test_panel_renders_without_dataset(self, qt_app):
        """FilterPanel must render without crashing when no dataset is loaded."""
        state = AppState()
        runner = WorkerRunner()
        panel = FilterPanel(state, runner)
        panel.show()
        qt_app.processEvents()

        assert panel.apply_btn is not None
        # Apply and add buttons should be disabled without a dataset
        assert not panel.apply_btn.isEnabled()
        assert not panel.add_filter_btn.isEnabled()
        panel.close()
        runner.pool.waitForDone(500)

    def test_panel_enables_on_dataset_load(self, qt_app):
        """After loading a dataset, the Apply and Add Filter buttons should be enabled."""
        state = AppState()
        runner = WorkerRunner()
        panel = FilterPanel(state, runner)
        df = _make_df()
        info = _make_info(df)

        state.set_dataset(df, info)
        qt_app.processEvents()

        assert panel.apply_btn.isEnabled()
        assert panel.add_filter_btn.isEnabled()
        assert panel.unique_activities_val.text() == "4"
        assert panel.variants_count_val.text() == "2"

        ops = [panel.attr_op_combo.itemText(i) for i in range(panel.attr_op_combo.count())]
        assert "starts_with" in ops
        assert "between" in ops

        attr_modes = [panel.attr_mode_combo.itemData(i) for i in range(panel.attr_mode_combo.count())]
        assert "exclude_case" in attr_modes

        time_modes = [panel.time_mode_combo.itemData(i) for i in range(panel.time_mode_combo.count())]
        assert "started_in" in time_modes

        panel.attr_op_combo.setCurrentText("between")
        qt_app.processEvents()
        assert not panel.attr_val_max_edit.isHidden()

        panel.attr_op_combo.setCurrentText("equals")
        qt_app.processEvents()
        assert panel.attr_val_max_edit.isHidden()

        panel.close()
        runner.pool.waitForDone(500)

    def test_attribute_dropdown_populated_on_dataset_load(self, qt_app):
        """Column dropdown must be populated with actual dataframe columns."""
        state = AppState()
        runner = WorkerRunner()
        panel = FilterPanel(state, runner)
        df = _make_df()
        info = _make_info(df)

        state.set_dataset(df, info)
        qt_app.processEvents()

        combo_items = [
            panel.attr_col_combo.itemText(i)
            for i in range(panel.attr_col_combo.count())
        ]
        assert config.ACTIVITY in combo_items
        assert config.CASE_ID in combo_items
        panel.close()
        runner.pool.waitForDone(500)

    def test_panel_disables_on_dataset_clear(self, qt_app):
        """After clearing dataset, buttons must disable and UI must reset."""
        state = AppState()
        runner = WorkerRunner()
        panel = FilterPanel(state, runner)
        df = _make_df()
        info = _make_info(df)
        state.set_dataset(df, info)
        qt_app.processEvents()

        state.clear_dataset()
        qt_app.processEvents()

        assert not panel.apply_btn.isEnabled()
        panel.close()
        runner.pool.waitForDone(500)

    def test_add_filter_to_pipeline_list(self, qt_app):
        """Adding an AttributeFilter via local_engine should populate the active filters list."""
        state = AppState()
        runner = WorkerRunner()
        panel = FilterPanel(state, runner)
        df = _make_df()
        info = _make_info(df)
        state.set_dataset(df, info)
        qt_app.processEvents()

        # Programmatically add a filter to local_engine and sync
        f = AttributeFilter(config.ACTIVITY, "equals", "O_Accepted", mode="case")
        panel.local_engine.add_filter(f)
        panel._sync_active_filters()
        qt_app.processEvents()

        assert panel.active_filters_list.count() == 1
        item_text = panel.active_filters_list.item(0).text()
        assert "O_Accepted" in item_text
        panel.close()
        runner.pool.waitForDone(500)

    def test_clear_pipeline_list(self, qt_app):
        """Clearing local_engine and syncing must empty the active filters list."""
        state = AppState()
        runner = WorkerRunner()
        panel = FilterPanel(state, runner)
        df = _make_df()
        info = _make_info(df)
        state.set_dataset(df, info)
        qt_app.processEvents()

        panel.local_engine.add_filter(AttributeFilter(config.ACTIVITY, "equals", "X"))
        panel.local_engine.add_filter(AttributeFilter(config.ACTIVITY, "equals", "Y"))
        panel._sync_active_filters()
        qt_app.processEvents()
        assert panel.active_filters_list.count() == 2

        panel.local_engine.clear_filters()
        panel._sync_active_filters()
        qt_app.processEvents()
        assert panel.active_filters_list.count() == 0
        panel.close()
        runner.pool.waitForDone(500)


class TestFilterPanelApply:
    def test_apply_filters_updates_state(self, qt_app):
        """After applying a filter that restricts cases, state.is_filtered must be True."""
        state = AppState()
        runner = WorkerRunner()
        panel = FilterPanel(state, runner)
        df = _make_df()
        info = _make_info(df)
        state.set_dataset(df, info)
        qt_app.processEvents()

        # Add a case-level attribute filter that keeps only cases with O_Accepted
        f = AttributeFilter(config.ACTIVITY, "equals", "O_Accepted", mode="case")
        panel.local_engine.add_filter(f)
        panel._sync_active_filters()
        qt_app.processEvents()

        # Trigger apply
        panel._on_apply_clicked()
        assert wait_until(qt_app, runner, lambda: state.is_filtered, timeout_ms=5000)

        filtered_df = state.df
        assert filtered_df is not None
        cases = set(filtered_df[config.CASE_ID].unique())
        assert "A" in cases     # has O_Accepted
        assert "B" not in cases  # doesn't have O_Accepted
        assert panel.unique_activities_val.text() == "3"
        assert panel.variants_count_val.text() == "1"
        panel.close()
        runner.pool.waitForDone(500)

    def test_reset_restores_raw_df(self, qt_app):
        """After reset, state.df should equal the raw (unfiltered) dataframe."""
        state = AppState()
        runner = WorkerRunner()
        panel = FilterPanel(state, runner)
        df = _make_df()
        info = _make_info(df)
        state.set_dataset(df, info)
        qt_app.processEvents()

        # Apply a restrictive filter
        panel.local_engine.add_filter(AttributeFilter(config.ACTIVITY, "equals", "O_Accepted", mode="case"))
        panel._on_apply_clicked()
        assert wait_until(qt_app, runner, lambda: state.is_filtered, timeout_ms=5000)
        assert state.df is not None and len(state.df) < len(df)

        # Reset
        panel._on_reset_all_clicked()
        qt_app.processEvents()

        assert not state.is_filtered
        assert state.df is not None
        assert len(state.df) == len(df)
        panel.close()
        runner.pool.waitForDone(500)

    def test_apply_without_dataset_does_nothing(self, qt_app):
        """Clicking Apply without a dataset should not raise errors."""
        state = AppState()
        runner = WorkerRunner()
        panel = FilterPanel(state, runner)

        # Should not raise
        panel._on_apply_clicked()
        qt_app.processEvents()

        assert not state.is_filtered
        panel.close()
        runner.pool.waitForDone(500)


# ---------------------------------------------------------------------------
# Tests: FilterPanel integration with MainWindow
# ---------------------------------------------------------------------------


class TestFilterPanelInMainWindow:
    def test_filter_panel_registered_in_main_window(self, qt_app):
        """MainWindow must expose filter_panel and register it in the page stack."""
        window = MainWindow()
        assert hasattr(window, "filter_panel")
        assert isinstance(window.filter_panel, FilterPanel)
        assert "Filter" in window.pages
        window.close()

    def test_navigate_to_filter_page(self, qt_app):
        """Navigating to 'Filter' in the sidebar must show the filter panel."""
        window = MainWindow()
        window.show_page("Filter")
        qt_app.processEvents()

        assert window.page_stack.currentWidget() is window.filter_panel
        window.close()

    def test_filter_propagates_to_state(self, qt_app):
        """Applying a filter from FilterPanel must update the shared AppState."""
        state = AppState()
        window = MainWindow(state=state)
        df = _make_df()
        info = _make_info(df)
        state.set_dataset(df, info)
        qt_app.processEvents()

        panel = window.filter_panel
        panel.local_engine.add_filter(
            AttributeFilter(config.ACTIVITY, "equals", "O_Accepted", mode="case")
        )
        panel._on_apply_clicked()
        assert wait_until(qt_app, window.worker_runner, lambda: state.is_filtered, timeout_ms=5000)

        filtered = state.df
        assert filtered is not None
        assert set(filtered[config.CASE_ID].unique()) == {"A"}
        window.close()
