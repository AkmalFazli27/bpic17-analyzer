from __future__ import annotations

import gzip
import shutil
import tempfile
from collections.abc import Callable
from functools import partial
from pathlib import Path

import pandas as pd

from bpic17.core.loader import load_mapped_xes, load_xes
from bpic17.core.log_schema import ColumnMapping, ColumnMappingError
from bpic17.models import LogInfo

ProgressCallback = Callable[[int], None]


def import_dataset(
    path: str | Path,
    mapping: ColumnMapping | None = None,
    progress_cb: ProgressCallback | None = None,
) -> tuple[pd.DataFrame, LogInfo] | ColumnMappingError:
    """Return a recoverable mapping error to the GUI for interactive correction."""
    options = {"mapping": mapping} if mapping is not None else {}
    try:
        return load_dataset_file(path, progress_cb=progress_cb, **options)
    except ColumnMappingError as exc:
        return ColumnMappingError(str(exc), exc.columns, exc.mapping)


def load_dataset_file(
    path: str | Path,
    progress_cb: ProgressCallback | None = None,
    *,
    mapping: ColumnMapping | None = None,
) -> tuple[pd.DataFrame, LogInfo]:
    """Load XES from disk, expanding gzip temporarily when required."""
    source = Path(path)
    filename = source.name.lower()
    if not filename.endswith((".xes", ".xes.gz")):
        raise ValueError("Pilih file XES (.xes atau .xes.gz).")
    if not source.is_file():
        raise FileNotFoundError(f"File XES tidak ditemukan: {source}")

    loader = load_xes if mapping is None else partial(load_mapped_xes, mapping=mapping)
    if not filename.endswith(".gz"):
        return loader(str(source), progress_cb=progress_cb)

    with tempfile.NamedTemporaryFile(
        suffix=".xes",
        delete=False,
    ) as handle:
        temp_path = Path(handle.name)

    try:
        if progress_cb is not None:
            progress_cb(0)
        try:
            with gzip.open(source, "rb") as compressed, temp_path.open("wb") as target:
                shutil.copyfileobj(compressed, target)
        except (OSError, EOFError) as exc:
            raise ValueError(f"Berkas .xes.gz tidak dapat dibuka: {source.name}.") from exc
        if progress_cb is not None:
            progress_cb(50)

        def forward_progress(value: int) -> None:
            if progress_cb is not None:
                progress_cb(50 + value // 2)

        df, info = loader(
            str(temp_path),
            progress_cb=forward_progress,
        )
        info.file_name = source.name
        return df, info
    finally:
        temp_path.unlink(missing_ok=True)
