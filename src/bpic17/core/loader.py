from __future__ import annotations

import pandas as pd

from bpic17.models import LogInfo, ValidationReport


def load_xes(path: str, progress_cb=None) -> tuple[pd.DataFrame, LogInfo]:
    # TODO A1: baca XES dengan PM4Py, tambah _order, validasi, urutkan.
    raise NotImplementedError("load_xes belum diimplementasikan oleh A1")


def validate_log(df: pd.DataFrame) -> ValidationReport:
    # TODO A1: validasi kolom wajib dan opsional.
    raise NotImplementedError("validate_log belum diimplementasikan oleh A1")
