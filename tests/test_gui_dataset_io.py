from __future__ import annotations

import gzip
from pathlib import Path

import pandas as pd
import pytest

from bpic17.gui import dataset_io
from bpic17.models import LogInfo


def _info() -> LogInfo:
    return LogInfo(
        file_name="temp.xes",
        status="valid",
        n_cases=1,
        n_events=1,
        attributes=["case:concept:name"],
    )


def test_gz_loader_cleans_temp_and_preserves_name(tmp_path, monkeypatch):
    source = tmp_path / "sample.xes.gz"
    with gzip.open(source, "wb") as handle:
        handle.write(b"dummy content")

    captured: dict[str, Path] = {}
    df = pd.DataFrame({"case:concept:name": ["C1"]})
    info = _info()

    def fake_load_xes(path, progress_cb=None):
        captured["path"] = Path(path)
        assert Path(path).exists()
        if progress_cb is not None:
            progress_cb(100)
        return df, info

    monkeypatch.setattr(dataset_io, "load_xes", fake_load_xes)

    loaded_df, loaded_info = dataset_io.load_dataset_file(source)

    assert loaded_df is df
    assert loaded_info.file_name == "sample.xes.gz"
    assert not captured["path"].exists()


def test_gz_loader_cleans_temp_on_error(tmp_path, monkeypatch):
    source = tmp_path / "broken.xes.gz"
    with gzip.open(source, "wb") as handle:
        handle.write(b"dummy content")

    captured: dict[str, Path] = {}

    def failing_load_xes(path, progress_cb=None):
        captured["path"] = Path(path)
        assert Path(path).exists()
        raise ValueError("gagal membaca")

    monkeypatch.setattr(dataset_io, "load_xes", failing_load_xes)

    with pytest.raises(ValueError, match="gagal membaca"):
        dataset_io.load_dataset_file(source)

    assert not captured["path"].exists()


def test_xes_loader_uses_source_path(tmp_path, monkeypatch):
    source = tmp_path / "sample.xes"
    source.write_text("dummy", encoding="utf-8")

    captured: dict[str, Path] = {}
    df = pd.DataFrame({"case:concept:name": ["C1"]})
    info = _info()

    def fake_load_xes(path, progress_cb=None):
        captured["path"] = Path(path)
        return df, info

    monkeypatch.setattr(dataset_io, "load_xes", fake_load_xes)

    dataset_io.load_dataset_file(source)

    assert captured["path"] == source
