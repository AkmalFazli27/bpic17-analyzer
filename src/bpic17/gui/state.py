from __future__ import annotations

from enum import Enum

import pandas as pd
from PySide6.QtCore import QObject, Signal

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

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._df: pd.DataFrame | None = None
        self._log_info: LogInfo | None = None
        self._overview: OverviewStats | None = None
        self._results_by_code: dict[str, list[AnalysisResult]] = {}
        self._dataset_status = DatasetStatus.EMPTY
        self._dataset_message = "Belum ada dataset yang dimuat."

    @property
    def df(self) -> pd.DataFrame | None:
        return self._df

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
        self._df = df
        self._log_info = log_info
        self._overview = None
        self._results_by_code.clear()
        self._dataset_status = DatasetStatus.READY
        self._dataset_message = message
        self.dataset_changed.emit()
        self.overview_changed.emit()
        self.results_changed.emit("")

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
        self._df = None
        self._log_info = None
        self._overview = None
        self._results_by_code.clear()
        self._dataset_status = DatasetStatus.EMPTY
        self._dataset_message = "Belum ada dataset yang dimuat."
        self.dataset_changed.emit()
        self.overview_changed.emit()
        self.results_changed.emit("")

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
