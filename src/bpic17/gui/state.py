from __future__ import annotations

from enum import Enum

import pandas as pd
from PySide6.QtCore import QObject, Signal

from bpic17.filters.engine import EngineResult, FilterEngine
from bpic17.models import AnalysisResult, LogInfo, OverviewStats


class DatasetStatus(str, Enum):
    EMPTY = "empty"
    LOADING = "loading"
    READY = "ready"
    ERROR = "error"


class AppState(QObject):
    """Shared application state for the BPIC17 Analyzer GUI."""

    dataset_changed = Signal()
    overview_changed = Signal()
    results_changed = Signal(str)
    filters_changed = Signal()

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._df: pd.DataFrame | None = None
        self._raw_df: pd.DataFrame | None = None
        self._log_info: LogInfo | None = None
        self._overview: OverviewStats | None = None
        self._results_by_code: dict[str, list[AnalysisResult]] = {}
        self._dataset_status = DatasetStatus.EMPTY
        self._dataset_message = "Belum ada dataset yang dimuat."
        self._is_filtered: bool = False
        self._filter_engine: FilterEngine = FilterEngine()
        self._last_engine_result: EngineResult | None = None

    @property
    def df(self) -> pd.DataFrame | None:
        return self._df

    @property
    def raw_df(self) -> pd.DataFrame | None:
        return self._raw_df if self._raw_df is not None else self._df

    @property
    def is_filtered(self) -> bool:
        return self._is_filtered

    @property
    def filter_engine(self) -> FilterEngine:
        return self._filter_engine

    @property
    def last_engine_result(self) -> EngineResult | None:
        return self._last_engine_result

    @property
    def log_info(self) -> LogInfo | None:
        return self._log_info

    @property
    def overview(self) -> OverviewStats | None:
        return self._overview

    @property
    def results_by_code(self) -> dict[str, list[AnalysisResult]]:
        return self._results_by_code

    @property
    def dataset_status(self) -> DatasetStatus:
        return self._dataset_status

    @property
    def dataset_message(self) -> str:
        return self._dataset_message

    @property
    def has_dataset(self) -> bool:
        return self._df is not None and self._log_info is not None

    def set_dataset(
        self,
        df: pd.DataFrame,
        log_info: LogInfo,
        *,
        message: str = "Dataset berhasil dimuat.",
    ) -> None:
        self._raw_df = df
        self._df = df
        self._log_info = log_info
        self._overview = None
        self._results_by_code.clear()
        self._dataset_status = DatasetStatus.READY
        self._dataset_message = message
        self._is_filtered = False
        self._filter_engine.clear_filters()
        self._last_engine_result = None
        self.dataset_changed.emit()
        self.overview_changed.emit()
        self.results_changed.emit("")
        self.filters_changed.emit()

    def set_dataset_status(
        self,
        status: DatasetStatus,
        message: str | None = None,
    ) -> None:
        self._dataset_status = status
        if message is not None:
            self._dataset_message = message
        self.dataset_changed.emit()

    def clear_dataset(self) -> None:
        self._raw_df = None
        self._df = None
        self._log_info = None
        self._overview = None
        self._results_by_code.clear()
        self._dataset_status = DatasetStatus.EMPTY
        self._dataset_message = "Belum ada dataset yang dimuat."
        self._is_filtered = False
        self._filter_engine.clear_filters()
        self._last_engine_result = None
        self.dataset_changed.emit()
        self.overview_changed.emit()
        self.results_changed.emit("")
        self.filters_changed.emit()

    def apply_filters(self, engine: FilterEngine | None = None) -> EngineResult | None:
        """Apply the filter engine pipeline to raw_df and update active df."""
        if self._raw_df is None:
            return None

        if engine is not None:
            self._filter_engine = engine

        result = self._filter_engine.apply(self._raw_df)
        self._last_engine_result = result
        self._df = result.filtered_df
        self._is_filtered = len(self._filter_engine.filters) > 0
        self._overview = None
        self._results_by_code.clear()
        self.dataset_changed.emit()
        self.overview_changed.emit()
        self.results_changed.emit("")
        self.filters_changed.emit()
        return result

    def reset_filters(self) -> None:
        """Reset dataset to original unmodified raw_df and clear filters."""
        if self._raw_df is not None:
            self._df = self._raw_df
        self._is_filtered = False
        self._filter_engine.clear_filters()
        self._last_engine_result = None
        self._overview = None
        self._results_by_code.clear()
        self.dataset_changed.emit()
        self.overview_changed.emit()
        self.results_changed.emit("")
        self.filters_changed.emit()

    def set_overview(self, overview: OverviewStats) -> None:
        self._overview = overview
        self.overview_changed.emit()

    def clear_overview(self) -> None:
        if self._overview is None:
            return
        self._overview = None
        self.overview_changed.emit()

    def set_results(
        self,
        code: str,
        results: AnalysisResult | list[AnalysisResult],
    ) -> None:
        normalized = results if isinstance(results, list) else [results]
        self._results_by_code[code] = list(normalized)
        self.results_changed.emit(code)

    def results_for(self, code: str) -> list[AnalysisResult]:
        return list(self._results_by_code.get(code, []))

    def all_results(self) -> list[AnalysisResult]:
        return [
            result
            for results in self._results_by_code.values()
            for result in results
        ]

    def reset_results(self) -> None:
        self._results_by_code.clear()
        self.results_changed.emit("")
