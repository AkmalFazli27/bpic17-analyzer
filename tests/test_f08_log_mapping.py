from __future__ import annotations

import pandas as pd
import pytest

from bpic17.config import ACTIVITY, CASE_ID, ORDER, TIMESTAMP
from bpic17.core.loader import load_mapped_xes, load_xes
from bpic17.core.log_schema import ColumnMapping, ColumnMappingError
from bpic17.gui.dataset_io import load_dataset_file


@pytest.fixture
def custom_xes(tmp_path):
    path = tmp_path / "custom.xes"
    path.write_text(
        """<log xes.version="1.0" xmlns="http://www.xes-standard.org/">
  <trace>
    <string key="visit" value="C1"/>
    <event>
      <string key="step" value="Second"/>
      <string key="phase" value="Finish"/>
      <date key="happened" value="2026-01-02T07:00:00+07:00"/>
    </event>
    <event>
      <string key="step" value="First"/>
      <string key="phase" value="Start"/>
      <date key="happened" value="2026-01-01T07:00:00+07:00"/>
    </event>
  </trace>
</log>""",
        encoding="utf-8",
    )
    return path


def test_custom_mapping_normalizes_columns_and_retains_original_attributes(custom_xes):
    mapping = ColumnMapping(case_id="case:visit", activity="step", timestamp="happened")
    with pytest.raises(ColumnMappingError, match="Kolom wajib") as caught:
        load_xes(str(custom_xes))
    assert set(caught.value.columns) == {"case:visit", "step", "phase", "happened"}

    df, info = load_mapped_xes(str(custom_xes), mapping)

    assert (info.n_cases, info.n_events) == (1, 2)
    assert set(info.attributes) == set(caught.value.columns)
    assert df.attrs["column_mapping"] == mapping
    assert df[CASE_ID].tolist() == ["C1", "C1"]
    assert df[ACTIVITY].tolist() == df["step"].tolist() == ["First", "Second"]
    assert df[TIMESTAMP].iloc[0] == pd.Timestamp("2026-01-01T00:00:00Z")
    assert df[ORDER].tolist() == [1, 0]


def test_invalid_mapping_reports_duplicate_roles_and_bad_timestamp(custom_xes):
    with pytest.raises(ColumnMappingError, match="berbeda"):
        load_mapped_xes(str(custom_xes), ColumnMapping("step", "step", "happened"))
    with pytest.raises(ColumnMappingError, match="2 timestamp"):
        load_mapped_xes(str(custom_xes), ColumnMapping("case:visit", "step", "phase"))


@pytest.mark.parametrize(
    ("filename", "data", "message"),
    [
        ("broken.xes", b"<log><trace>", "sebagai log XES"),
        ("broken.xes.gz", b"invalid gzip", "tidak dapat dibuka"),
        ("empty.xes", b"<log/>", "Log XES kosong"),
        ("wrong.csv.gz", b"not an XES file", "Pilih file XES"),
    ],
)
def test_invalid_files_report_a_reason(tmp_path, filename, data, message):
    path = tmp_path / filename
    path.write_bytes(data)
    with pytest.raises(ValueError, match=message):
        load_dataset_file(path)


def test_gui_import_dialog_and_active_mapping_correction(qt_app, custom_xes, monkeypatch):
    from PySide6.QtWidgets import QComboBox, QDialogButtonBox, QFileDialog

    from bpic17.gui.panels.dataset_panel import DatasetPanel
    from bpic17.gui.state import DatasetStatus
    from bpic17.gui.widgets.column_mapping_dialog import ColumnMappingDialog
    from tests.gui_helpers import wait_until

    panel = DatasetPanel()
    panel.show()
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *args: (str(custom_xes), "XES"))
    panel.import_button.click()

    def visible_dialog():
        return next(
            (dialog for dialog in panel.findChildren(ColumnMappingDialog) if dialog.isVisible()),
            None,
        )

    assert wait_until(qt_app, panel.runner, visible_dialog)
    dialog = visible_dialog()
    case_id, activity, timestamp = dialog.findChildren(QComboBox)
    apply_button = dialog.findChild(QDialogButtonBox).button(QDialogButtonBox.StandardButton.Ok)
    case_id.setCurrentText("case:visit")
    activity.setCurrentText("step")
    timestamp.setCurrentText("step")
    assert not apply_button.isEnabled()
    timestamp.setCurrentText("happened")
    apply_button.click()

    assert wait_until(qt_app, panel.runner, lambda: panel.state.dataset_status is DatasetStatus.READY)
    assert panel.cases_value.text() == "1"
    assert panel.events_value.text() == panel.activities_value.text() == "2"
    assert panel.attributes_value.text() == "4"
    assert "Aktivitas · step" in panel.mapping_value.text()
    first_df = panel.state.df

    panel.mapping_button.click()
    dialog = visible_dialog()
    dialog.findChildren(QComboBox)[1].setCurrentText("phase")
    dialog.findChild(QDialogButtonBox).button(QDialogButtonBox.StandardButton.Ok).click()

    assert wait_until(qt_app, panel.runner, lambda: panel.state.df is not first_df)
    assert panel.state.df[ACTIVITY].tolist() == ["Start", "Finish"]
    assert "Aktivitas · phase" in panel.mapping_value.text()
    panel.close()
