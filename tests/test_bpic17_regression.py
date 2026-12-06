"""Tes regresi Tahap 1 (BPIC17 & Exercise lama) setelah integrasi Tahap 2 (Anggota 5).

Memastikan penambahan halaman Process Discovery tidak merusak atau mengubah
perilaku Exercise 11.7 A-E, 11.15, 11.18, 11.22, Overview, Explorer, dan Export,
baik pada log sintetis deterministik maupun pada berkas BPIC17 asli (`slow`).
"""

from __future__ import annotations

from pathlib import Path

import pytest

from bpic17.analysis.ex_11_15 import run_11_15
from bpic17.analysis.ex_11_18 import run_11_18
from bpic17.analysis.ex_11_22 import run_11_22
from bpic17.analysis.ex_11_7 import run_11_7
from bpic17.core.overview import build_overview
from bpic17.export.exporter import export_summary
from bpic17.gui.dataset_io import load_dataset_file
from tests.helpers import make_log

REPO = Path(__file__).resolve().parents[1]
BPIC17_CANDIDATES = [
    REPO / "datasets" / "BPI Challenge 2017.xes.gz",
    REPO / "data" / "BPI Challenge 2017.xes",
    REPO / "data" / "BPI Challenge 2017.xes.gz",
    REPO / "data" / "BPIC17.xes",
]


def _regression_synthetic_log():
    return make_log(
        [
            # Case 1: Accepted + two complete W_Assess Potential Fraud by same resource R1
            {
                "case": "Case_1",
                "activity": "W_Assess Potential Fraud",
                "timestamp": "2016-01-01 00:00:00",
                "lifecycle": "complete",
                "resource": "User_1",
            },
            {
                "case": "Case_1",
                "activity": "W_Assess Potential Fraud",
                "timestamp": "2016-01-02 00:00:00",
                "lifecycle": "complete",
                "resource": "User_1",
            },
            {
                "case": "Case_1",
                "activity": "O_Accepted",
                "timestamp": "2016-01-03 00:00:00",
                "lifecycle": "complete",
                "resource": "User_2",
            },
            # Case 2: O_Cancelled followed by O_Accepted; two Fraud completes by DIFFERENT resources
            {
                "case": "Case_2",
                "activity": "W_Assess Potential Fraud",
                "timestamp": "2016-02-01 00:00:00",
                "lifecycle": "complete",
                "resource": "User_1",
            },
            {
                "case": "Case_2",
                "activity": "O_Cancelled",
                "timestamp": "2016-02-02 00:00:00",
                "lifecycle": "complete",
                "resource": "User_2",
            },
            {
                "case": "Case_2",
                "activity": "W_Assess Potential Fraud",
                "timestamp": "2016-02-03 00:00:00",
                "lifecycle": "complete",
                "resource": "User_3",
            },
            {
                "case": "Case_2",
                "activity": "O_Accepted",
                "timestamp": "2016-02-05 00:00:00",
                "lifecycle": "complete",
                "resource": "User_2",
            },
            # Case 3: Refused, ends with O_Cancelled
            {
                "case": "Case_3",
                "activity": "O_Refused",
                "timestamp": "2016-03-01 00:00:00",
                "lifecycle": "complete",
                "resource": "User_4",
            },
            {
                "case": "Case_3",
                "activity": "O_Cancelled",
                "timestamp": "2016-03-02 00:00:00",
                "lifecycle": "complete",
                "resource": "User_4",
            },
        ]
    )


def test_tahap1_exercises_synthetic_regression(tmp_path):
    df = _regression_synthetic_log()

    overview = build_overview(df)
    assert overview.n_cases == 3
    assert overview.n_events == 9

    r_11_7 = {r.code: r for r in run_11_7(df)}
    assert r_11_7["11.7-A"].n_cases == 3
    assert r_11_7["11.7-B"].mean_cycle_days == pytest.approx((2.0 + 4.0 + 1.0) / 3.0)
    assert r_11_7["11.7-C"].case_ids == ["Case_1", "Case_2"]
    assert r_11_7["11.7-D"].case_ids == ["Case_3"]
    assert r_11_7["11.7-E"].case_ids == ["Case_3"]

    r_11_15 = run_11_15(df)
    assert r_11_15.n_cases == 2
    assert r_11_15.case_ids == ["Case_1", "Case_2"]

    r_11_18 = run_11_18(df)
    assert r_11_18.n_cases == 1
    assert r_11_18.case_ids == ["Case_1"]

    r_11_22 = run_11_22(df)
    assert r_11_22.n_cases == 1
    assert r_11_22.case_ids == ["Case_2"]

    csv_out = tmp_path / "summary.csv"
    export_summary([*r_11_7.values(), r_11_15, r_11_18, r_11_22], str(csv_out))
    assert csv_out.is_file()


def test_tahap1_gui_exercise_panels_still_work_alongside_discovery(qt_app):
    pytest.importorskip("PySide6")
    from bpic17.gui.main_window import MainWindow
    from bpic17.models import LogInfo
    from tests.gui_helpers import wait_until

    df = _regression_synthetic_log()
    info = LogInfo(
        file_name="bpic17_synthetic.xes",
        status="valid",
        n_cases=3,
        n_events=9,
        attributes=list(df.columns),
    )

    window = MainWindow()
    try:
        window.state.set_dataset(df, info)
        assert wait_until(
            qt_app,
            window.worker_runner,
            lambda: window.state.overview is not None,
        )

        window.show_page("Exercise 11.7")
        window.ex_11_7_panel.run_analysis()
        assert wait_until(
            qt_app,
            window.worker_runner,
            lambda: not window.ex_11_7_panel.is_running
            and len(window.state.results_for("11.7")) == 5,
        )

        window.show_page("Exercise 11.18")
        window.ex_11_18_panel.run_analysis()
        assert wait_until(
            qt_app,
            window.worker_runner,
            lambda: not window.ex_11_18_panel.is_running
            and len(window.state.results_for("11.18")) == 1,
        )
        assert window.state.results_for("11.18")[0].n_cases == 1
    finally:
        window.close()


@pytest.mark.slow
def test_real_bpic17_exercises_unchanged():
    target = next((p for p in BPIC17_CANDIDATES if p.is_file()), None)
    if target is None:
        pytest.skip("Dataset BPIC17 tidak tersedia di mesin uji.")

    df, info = load_dataset_file(target)
    assert info.n_cases == 31509
    assert info.n_events > 1_000_000

    res_11_7 = {r.code: r for r in run_11_7(df)}
    assert res_11_7["11.7-A"].n_cases == 31509
    assert res_11_7["11.7-C"].n_cases == 17228
    assert res_11_7["11.7-D"].n_cases == 3753
    assert res_11_7["11.7-E"].n_cases == 8018

    res_11_15 = run_11_15(df)
    assert res_11_15.n_cases == 13

    res_11_18 = run_11_18(df)
    assert res_11_18.n_cases == 3

    res_11_22 = run_11_22(df)
    assert res_11_22.n_cases > 0
