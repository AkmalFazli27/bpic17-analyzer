from __future__ import annotations

import gzip
import shutil
import tempfile
from collections.abc import Callable
from pathlib import Path

import pandas as pd

from bpic17.core.loader import load_xes
from bpic17.models import LogInfo

ProgressCallback = Callable[[int], None]


def load_dataset_file(
    path: str | Path,
    progress_cb: ProgressCallback | None = None,
) -> tuple[pd.DataFrame, LogInfo]:
    """Load a .xes or .xes.gz file through the A1 loader contract.

    Compressed files are expanded to a temporary .xes file so the existing
    loader remains unchanged. The temporary file is always removed.
    """
    source = Path(path)
    if source.suffix.lower() != ".gz":
        return load_xes(str(source), progress_cb=progress_cb)

    with tempfile.NamedTemporaryFile(
        suffix=".xes",
        delete=False,
    ) as handle:
        temp_path = Path(handle.name)

    try:
        if progress_cb is not None:
            progress_cb(0)
        with gzip.open(source, "rb") as compressed:
            with temp_path.open("wb") as target:
                shutil.copyfileobj(compressed, target)
        if progress_cb is not None:
            progress_cb(50)

        def forward_progress(value: int) -> None:
            if progress_cb is not None:
                progress_cb(50 + value // 2)

        df, info = load_xes(
            str(temp_path),
            progress_cb=forward_progress,
        )
        info.file_name = source.name
        return df, info
    finally:
        temp_path.unlink(missing_ok=True)
