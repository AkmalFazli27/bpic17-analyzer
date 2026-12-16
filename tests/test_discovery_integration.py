"""Tes integrasi end-to-end Process Discovery, evaluasi kualitas, dan GUI (Anggota 5).

Semua log sintetis dibuat di dalam kode tes (tanpa berkas dataset di repositori).
Cakupan:
- Alur impor XES -> prepare_log sekali -> Alpha Miner & Inductive Miner ->
  soundness + empat metrik kualitas -> tab Alpha & Inductive terpisah.
- Pindah tab tidak menghapus hasil tab lain; header halaman sinkron per tab.
- Model Not Sound `(False, {...})` ditampilkan sebagai `Not Sound` beserta diagnostik.
- Kegagalan metrik menghasilkan `N/A` beserta alasan (tidak pernah `0`), baik
  di kartu GUI maupun ekspor JSON/CSV Catatan Eksekusi.
- Kegagalan discovery menghapus hasil lama di tab terkait dan menampilkan pesan ramah.
- Perubahan filter / pemetaan kolom / dataset membuang hasil model lama.
- Penyelesaian worker yang terlambat (stale) diabaikan sepenuhnya.
- Ketidaktersediaan Graphviz menampilkan banner petunjuk dari `check_graphviz()`.
"""

from __future__ import annotations

import csv
import json
import threading
from pathlib import Path

import pandas as pd
import pm4py
import pytest

pytest.importorskip("PySide6")

from bpic17.filters.attribute_filter import AttributeFilter
from bpic17.filters.engine import FilterEngine
from bpic17.gui.dataset_io import load_dataset_file
from bpic17.gui.main_window import MainWindow
from bpic17.gui.panels.discovery_panel import DiscoveryPanel
from bpic17.gui.state import AppState, DatasetStatus
from bpic17.mining.discovery import DiscoveryError, run_alpha, run_inductive
from bpic17.mining.preprocess import prepare_log
from bpic17.mining.quality import evaluate_quality
from bpic17.mining.render import GRAPHVIZ_INSTALL_HINT, GraphvizNotFoundError
from bpic17.models import LogInfo, MetricValue, QualityReport
from tests.gui_helpers import wait_until
from tests.helpers import make_log

_MOCK_SVG = (
    b'<?xml version="1.0" encoding="UTF-8"?>\n'
    b'<svg xmlns="http://www.w3.org/2000/svg" width="200" height="100" viewBox="0 0 200 100">\n'
    b'  <rect x="0" y="0" width="200" height="100" fill="#ffffff"/>\n'
    b'  <circle cx="40" cy="50" r="16" fill="#ffffff" stroke="#000000"/>\n'
    b'  <rect x="80" y="34" width="48" height="32" fill="#ffffff" stroke="#000000"/>\n'
    b'  <circle cx="164" cy="50" r="16" fill="#ffffff" stroke="#000000"/>\n'
    b"</svg>\n"
)


def _synthetic_clinical_events() -> list[dict]:
    """Log klinis sintetis kecil dengan percabangan dan pengulangan ringan."""
    return [
        {"case": "P01", "activity": "Registration", "timestamp": "2024-01-01 08:00:00"},
        {"case": "P01", "activity": "Triage", "timestamp": "2024-01-01 08:15:00"},
        {"case": "P01", "activity": "Lab Test", "timestamp": "2024-01-01 09:00:00"},
        {"case": "P01", "activity": "Discharge", "timestamp": "2024-01-01 12:00:00"},
        {"case": "P02", "activity": "Registration", "timestamp": "2024-01-02 08:00:00"},
        {"case": "P02", "activity": "Triage", "timestamp": "2024-01-02 08:20:00"},
        {"case": "P02", "activity": "Antibiotics", "timestamp": "2024-01-02 09:10:00"},
        {"case": "P02", "activity": "Discharge", "timestamp": "2024-01-02 14:00:00"},
        {"case": "P03", "activity": "Registration", "timestamp": "2024-01-03 07:30:00"},
        {"case": "P03", "activity": "Triage", "timestamp": "2024-01-03 07:45:00"},
        {"case": "P03", "activity": "Lab Test", "timestamp": "2024-01-03 08:30:00"},
        {"case": "P03", "activity": "Antibiotics", "timestamp": "2024-01-03 09:30:00"},
        {"case": "P03", "activity": "Discharge", "timestamp": "2024-01-03 16:00:00"},
    ]


def _synthetic_df_and_info() -> tuple[pd.DataFrame, LogInfo]:
    df = make_log(_synthetic_clinical_events())
    info = LogInfo(
        file_name="synthetic_clinical.xes",
        status="valid",
        n_cases=int(df["case:concept:name"].nunique()),
        n_events=len(df),
        attributes=list(df.columns),
    )
    return df, info


def _write_synthetic_xes(target: Path) -> Path:
    df = make_log(_synthetic_clinical_events()).drop(columns=["_order"])
    df["case:concept:name"] = df["case:concept:name"].astype(str)
    df["concept:name"] = df["concept:name"].astype(str)
    df["time:timestamp"] = pd.to_datetime(df["time:timestamp"], utc=True)
    event_log = pm4py.convert_to_event_log(df, case_id_key="case:concept:name")
    pm4py.write_xes(event_log, str(target))
    return target


def test_end_to_end_xes_import_alpha_inductive_tabs_and_exports(qt_app, tmp_path):
    """Impor XES nyata -> prepare_log sekali -> Alpha & Inductive -> metrik -> ekspor JSON/CSV."""
    xes_file = _write_synthetic_xes(tmp_path / "synthetic_sepsis_like.xes")
    df_loaded, info_loaded = load_dataset_file(xes_file)
    assert info_loaded.n_cases == 3
    assert info_loaded.n_events == 13

    prepare_calls: list[int] = []

    def tracked_prepare(df, mapping=None):
        prepare_calls.append(len(df))
        return prepare_log(df, mapping)

    state = AppState()
    panel = DiscoveryPanel(
        state=state,
        prepare_log_fn=tracked_prepare,
        render_fn=lambda _n, _im, _fm: _MOCK_SVG,
        graphviz_checker=lambda: (True, "dot - graphviz mock"),
    )
    state.set_dataset(df_loaded, info_loaded)
    qt_app.processEvents()

    assert panel.log_name_value.text() == "synthetic_sepsis_like.xes"
    assert "3 case" in panel.counts_value.text()
    assert "13 event" in panel.counts_value.text()
    assert panel.filter_value.text() == "Tanpa filter"
    assert panel.pm4py_value.text() == pm4py.__version__
    assert panel.discovery_time_value.text() == "-"

    # 1. Jalankan Alpha Miner
    panel.run_discovery("alpha")
    assert wait_until(
        qt_app,
        panel.runner,
        lambda: (
            not panel.is_running
            and panel.report_for("alpha") is not None
            and panel.tab_for("alpha").petri_view.has_svg
        ),
        timeout_ms=25000,
    )
    assert len(prepare_calls) == 1

    alpha_model = panel.model_for("alpha")
    alpha_report = panel.report_for("alpha")
    assert alpha_model is not None and alpha_report is not None
    assert alpha_model.params == {}
    assert alpha_model.discovery_seconds > 0

    # 2. Jalankan Heuristics Miner & Inductive Miner -> memakai PreparedLog yang sama!
    panel.run_discovery("heuristics")
    assert wait_until(
        qt_app,
        panel.runner,
        lambda: (
            not panel.is_running
            and panel.report_for("heuristics") is not None
            and panel.tab_for("heuristics").petri_view.has_svg
        ),
        timeout_ms=25000,
    )
    heuristics_model = panel.model_for("heuristics")
    heuristics_report = panel.report_for("heuristics")
    assert heuristics_model is not None and heuristics_report is not None
    assert heuristics_model.params == {
        "dependency_threshold": 0.5,
        "and_threshold": 0.65,
        "loop_two_threshold": 0.5,
    }
    assert heuristics_model.data_signature == alpha_model.data_signature

    panel.run_discovery("inductive", noise_threshold=0.0)
    assert wait_until(
        qt_app,
        panel.runner,
        lambda: (
            not panel.is_running
            and panel.report_for("inductive") is not None
            and panel.tab_for("inductive").petri_view.has_svg
        ),
        timeout_ms=25000,
    )
    # prepare_log dipanggil tepat SATU kali untuk ketiga miner!
    assert len(prepare_calls) == 1

    inductive_model = panel.model_for("inductive")
    inductive_report = panel.report_for("inductive")
    assert inductive_model is not None and inductive_report is not None
    assert inductive_model.params == {"noise_threshold": 0.0}
    assert inductive_model.data_signature == alpha_model.data_signature
    assert inductive_report.soundness.value is True
    assert panel.tab_for("inductive").quality_card.soundness_badge.text() == "Sound"

    # 3. Pindah tab bolak-balik tidak menghapus hasil tab lain
    panel.model_tabs.setCurrentIndex(0)
    qt_app.processEvents()
    assert panel.model_for("alpha") is alpha_model
    assert panel.model_for("heuristics") is heuristics_model
    assert panel.model_for("inductive") is inductive_model
    assert panel.tab_for("alpha").petri_view.has_svg
    assert panel.tab_for("heuristics").petri_view.has_svg
    assert panel.tab_for("inductive").petri_view.has_svg
    assert f"{alpha_model.discovery_seconds:.4f} s" == panel.discovery_time_value.text()

    panel.model_tabs.setCurrentIndex(1)
    qt_app.processEvents()
    assert f"{heuristics_model.discovery_seconds:.4f} s" == panel.discovery_time_value.text()

    panel.model_tabs.setCurrentIndex(2)
    qt_app.processEvents()
    assert f"{inductive_model.discovery_seconds:.4f} s" == panel.discovery_time_value.text()

    # 3b. Verifikasi tabel perbandingan kualitas ketiga algoritma
    comp_df = panel.comparison_model.dataframe
    assert list(comp_df.columns) == [
        "Parameter",
        "Alpha Miner",
        "Heuristics Miner",
        "Inductive Miner",
    ]
    assert list(comp_df["Parameter"]) == [
        "Soundness",
        "Fitness",
        "Precision",
        "Generalization",
        "Simplicity",
        "Place",
        "Visible Transition",
        "Silent Transition",
        "Arc",
    ]
    assert comp_df.loc[comp_df["Parameter"] == "Soundness", "Inductive Miner"].iloc[0] == "Sound"

    # 4. Verifikasi Catatan Eksekusi & ekspor JSON/CSV
    assert len(panel.execution_records) == 3
    json_path = panel.export_json(tmp_path / "runs.json")
    csv_path = panel.export_csv(tmp_path / "runs.csv")
    assert json_path is not None and json_path.exists()
    assert csv_path is not None and csv_path.exists()

    payload = json.loads(json_path.read_text(encoding="utf-8"))
    assert payload["record_count"] == 3
    assert [r["algorithm"] for r in payload["runs"]] == ["alpha", "heuristics", "inductive"]
    assert payload["runs"][0]["dataset"] == "synthetic_sepsis_like.xes"
    assert payload["runs"][2]["params"] == {"noise_threshold": 0.0}
    assert payload["runs"][2]["soundness"]["display"] == "Sound"
    assert payload["runs"][2]["pm4py_version"] == pm4py.__version__

    with csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 3
    assert rows[0]["algorithm"] == "alpha"
    assert rows[0]["params"] == "default"
    assert rows[1]["algorithm"] == "heuristics"
    assert rows[2]["algorithm"] == "inductive"
    assert rows[2]["params"] == "noise_threshold = 0.0"
    assert rows[2]["n_cases"] == "3"
    assert rows[2]["n_events"] == "13"


def test_filter_and_mapping_changes_discard_stale_models_on_both_tabs(qt_app):
    """Saat filter atau pemetaan kolom berubah, hasil kedua tab wajib dibuang."""
    df, info = _synthetic_df_and_info()
    state = AppState()
    panel = DiscoveryPanel(
        state=state,
        render_fn=lambda _n, _im, _fm: _MOCK_SVG,
        graphviz_checker=lambda: (True, "ok"),
    )
    state.set_dataset(df, info)

    for algo in ("alpha", "inductive"):
        panel.run_discovery(algo)
        assert wait_until(
            qt_app,
            panel.runner,
            lambda a=algo: not panel.is_running and panel.report_for(a) is not None,
            timeout_ms=25000,
        )

    assert panel.model_for("alpha") is not None
    assert panel.model_for("inductive") is not None

    # Terapkan filter -> kedua model harus langsung dibuang
    engine = FilterEngine([AttributeFilter("concept:name", "equals", "Lab Test")])
    state.apply_filters(engine)
    qt_app.processEvents()

    assert state.model_results == {}
    assert state.prepared_log is None
    assert panel.model_for("alpha") is None
    assert panel.model_for("inductive") is None
    assert panel.report_for("alpha") is None
    assert panel.report_for("inductive") is None
    assert not panel.tab_for("alpha").petri_view.has_svg
    assert not panel.tab_for("inductive").petri_view.has_svg
    assert panel.discovery_time_value.text() == "-"
    assert "1 filter aktif" in panel.filter_value.text()

    # Jalankan kembali pada data terfilter, lalu ubah pemetaan kolom -> dibuang lagi
    panel.run_discovery("inductive")
    assert wait_until(
        qt_app,
        panel.runner,
        lambda: not panel.is_running and panel.report_for("inductive") is not None,
        timeout_ms=25000,
    )
    assert panel.model_for("inductive") is not None

    state.set_column_mapping(
        {
            "case_id": "case:concept:name",
            "activity": "concept:name",
            "timestamp": "time:timestamp",
        }
    )
    qt_app.processEvents()

    assert panel.model_for("inductive") is None
    assert panel.report_for("inductive") is None
    assert not panel.tab_for("inductive").petri_view.has_svg


def test_late_worker_completion_after_filter_change_is_ignored(qt_app):
    """Hasil worker yang selesai terlambat setelah data berubah wajib diabaikan."""
    df, info = _synthetic_df_and_info()
    state = AppState()

    started = threading.Event()
    release = threading.Event()

    def slow_alpha(prepared):
        started.set()
        release.wait(timeout=4.0)
        return run_alpha(prepared)

    panel = DiscoveryPanel(
        state=state,
        run_alpha_fn=slow_alpha,
        render_fn=lambda _n, _im, _fm: _MOCK_SVG,
        graphviz_checker=lambda: (True, "ok"),
    )
    state.set_dataset(df, info)

    panel.run_discovery("alpha")
    assert started.wait(timeout=2.0)

    # Ubah filter saat worker masih berjalan di background
    engine = FilterEngine([AttributeFilter("concept:name", "equals", "Antibiotics")])
    state.apply_filters(engine)
    qt_app.processEvents()

    # Lepaskan worker lama dan tunggu pool selesai
    release.set()
    assert wait_until(
        qt_app,
        panel.runner,
        lambda: panel.runner.active_worker_count == 0,
        timeout_ms=5000,
    )
    qt_app.processEvents()

    assert state.model_results == {}
    assert panel.model_for("alpha") is None
    assert panel.report_for("alpha") is None
    assert len(panel.execution_records) == 0


def test_metric_failure_and_not_sound_never_become_zero(qt_app, tmp_path, monkeypatch):
    """Soundness False -> Not Sound; kegagalan metrik -> N/A + alasan (bukan 0)."""
    df, info = _synthetic_df_and_info()
    state = AppState()

    diagnostics = {"dead_transitions": ["Lab Test"], "is_wf_net": False}
    monkeypatch.setattr(
        pm4py,
        "check_soundness",
        lambda net, im, fm: (False, diagnostics),
    )

    def failing_precision(log, net, im, fm):
        raise RuntimeError("Simulasi kegagalan replay precision")

    monkeypatch.setattr(
        pm4py,
        "precision_token_based_replay",
        failing_precision,
    )

    panel = DiscoveryPanel(
        state=state,
        render_fn=lambda _n, _im, _fm: _MOCK_SVG,
        graphviz_checker=lambda: (True, "ok"),
    )
    state.set_dataset(df, info)

    panel.run_discovery("alpha")
    assert wait_until(
        qt_app,
        panel.runner,
        lambda: not panel.is_running and panel.report_for("alpha") is not None,
        timeout_ms=25000,
    )

    card = panel.tab_for("alpha").quality_card
    assert card.soundness_badge.text() == "Not Sound"
    assert "dead_transitions" in card.diagnostics_banner.detail_edit.toPlainText()

    # Precision gagal -> N/A beserta alasan, TIDAK boleh "0" atau "0.000"
    assert card.precision_card.value_label.text() == "N/A"
    assert "Simulasi kegagalan replay precision" in card.precision_card.subtitle_label.text()
    comp_df = panel.comparison_model.dataframe
    prec_cell = comp_df.loc[comp_df["Parameter"] == "Precision", "Alpha Miner"].iloc[0]
    assert prec_cell.startswith("N/A (")
    assert "Simulasi kegagalan replay precision" in prec_cell

    # Metrik lain tetap tampil normal
    assert card.fitness_card.value_label.text() != "N/A"
    assert card.generalization_card.value_label.text() != "N/A"
    assert card.simplicity_card.value_label.text() != "N/A"

    # Cek JSON dan CSV Catatan Eksekusi: tidak boleh ada angka 0 palsu
    json_path = panel.export_json(tmp_path / "na_check.json")
    csv_path = panel.export_csv(tmp_path / "na_check.csv")
    assert json_path is not None and csv_path is not None

    exported_json = json.loads(json_path.read_text(encoding="utf-8"))["runs"][0]
    assert exported_json["soundness"]["display"] == "Not Sound"
    assert exported_json["soundness"]["value"] is False
    assert exported_json["precision"]["status"] == "na"
    assert exported_json["precision"]["value"] is None
    assert exported_json["precision"]["display"] == "N/A"
    assert "Simulasi kegagalan replay precision" in exported_json["precision"]["reason"]

    with csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
        row = next(csv.DictReader(handle))
    assert row["soundness"] == "Not Sound"
    assert row["precision"] == "N/A"
    assert row["precision_status"] == "na"
    assert "Simulasi kegagalan replay precision" in row["precision_reason"]


def test_discovery_failure_clears_old_result_and_preserves_other_tab(qt_app):
    """Saat gagal, hasil lama di tab tersebut dibersihkan; tab lain tidak terhapus."""
    df, info = _synthetic_df_and_info()
    state = AppState()

    should_fail = {"alpha": False}

    def conditional_alpha(prepared):
        if should_fail["alpha"]:
            raise DiscoveryError("Discovery alpha gagal: struktur log rusak")
        return run_alpha(prepared)

    panel = DiscoveryPanel(
        state=state,
        run_alpha_fn=conditional_alpha,
        render_fn=lambda _n, _im, _fm: _MOCK_SVG,
        graphviz_checker=lambda: (True, "ok"),
    )
    state.set_dataset(df, info)

    # Jalankan Alpha dan Inductive hingga sukses lebih dulu
    for algo in ("alpha", "inductive"):
        panel.run_discovery(algo)
        assert wait_until(
            qt_app,
            panel.runner,
            lambda a=algo: not panel.is_running and panel.report_for(a) is not None,
            timeout_ms=25000,
        )

    # Sekarang paksa eksekusi ulang Alpha gagal
    should_fail["alpha"] = True
    panel.run_discovery("alpha")
    assert wait_until(
        qt_app,
        panel.runner,
        lambda: not panel.is_running and bool(panel.last_error),
        timeout_ms=5000,
    )

    alpha_tab = panel.tab_for("alpha")
    assert panel.model_for("alpha") is None
    assert panel.report_for("alpha") is None
    assert not alpha_tab.petri_view.has_svg
    assert alpha_tab.quality_card.report is None
    assert not alpha_tab.error_banner.isHidden()
    assert "struktur log rusak" in alpha_tab.error_banner.message_label.text()
    assert "Traceback" in alpha_tab.error_banner.detail_edit.toPlainText()

    # Tab Inductive tetap utuh karena log aktif belum berubah
    assert panel.model_for("inductive") is not None
    assert panel.report_for("inductive") is not None
    assert panel.tab_for("inductive").petri_view.has_svg


def test_missing_graphviz_displays_guidance_and_still_evaluates_quality(qt_app):
    """Bila Graphviz belum terpasang, petunjuk muncul namun discovery & metrik tetap jalan."""
    df, info = _synthetic_df_and_info()
    state = AppState()

    def missing_dot_render(_net, _im, _fm):
        raise GraphvizNotFoundError(GRAPHVIZ_INSTALL_HINT)

    panel = DiscoveryPanel(
        state=state,
        render_fn=missing_dot_render,
        graphviz_checker=lambda: (False, GRAPHVIZ_INSTALL_HINT),
    )
    state.set_dataset(df, info)

    assert not panel.graphviz_banner.isHidden()
    assert "Graphviz" in panel.graphviz_banner.message_label.text()
    assert "winget install Graphviz.Graphviz" in panel.graphviz_banner.detail_edit.toPlainText()

    panel.run_discovery("inductive", noise_threshold=0.0)
    assert wait_until(
        qt_app,
        panel.runner,
        lambda: (
            not panel.is_running
            and panel.report_for("inductive") is not None
            and not panel.tab_for("inductive").petri_view.is_rendering
        ),
        timeout_ms=25000,
    )

    tab = panel.tab_for("inductive")
    assert not tab.petri_view.has_svg
    assert "Graphviz" in tab.petri_view.error_banner.message_label.text()
    assert tab.quality_card.soundness_badge.text() == "Sound"
    assert tab.quality_card.fitness_card.value_label.text() != "-"


def test_main_window_full_discovery_flow_from_xes(qt_app, tmp_path):
    """Integrasi penuh lewat MainWindow: load_dataset XES -> halaman Process Discovery."""
    xes_file = _write_synthetic_xes(tmp_path / "window_flow.xes")
    window = MainWindow()
    try:
        window.load_dataset(xes_file)
        assert wait_until(
            qt_app,
            window.worker_runner,
            lambda: window.state.dataset_status is DatasetStatus.READY,
            timeout_ms=25000,
        )

        window.show_page("Process Discovery")
        assert window.page_stack.currentWidget() is window.discovery_panel

        # Gunakan mock SVG hanya bila dot belum terpasang di mesin uji
        has_dot, _ = window.discovery_panel._graphviz_checker()
        if not has_dot:
            window.discovery_panel._render_fn = lambda _n, _im, _fm: _MOCK_SVG

        window.discovery_panel.run_discovery("inductive", noise_threshold=0.0)
        assert wait_until(
            qt_app,
            window.worker_runner,
            lambda: (
                not window.discovery_panel.is_running
                and window.discovery_panel.report_for("inductive") is not None
            ),
            timeout_ms=15000,
        )
        assert window.discovery_panel.log_name_value.text() == "window_flow.xes"
        assert len(window.discovery_panel.execution_records) == 1
    finally:
        window.close()
