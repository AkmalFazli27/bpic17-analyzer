from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from bpic17 import config  # noqa: E402
from scripts.demo_backend import (  # noqa: E402
    _find_c_d_case,
    _find_mid_cancel_case,
    _first_case,
    _normalize_contract,
    _parse_sections,
    run_demo,
)
from tests.helpers import make_log  # noqa: E402


@pytest.fixture
def demo_log() -> pd.DataFrame:
    return make_log(
        [
            {
                "case": "C1",
                "activity": "O_Accepted",
                "timestamp": "2020-01-01 00:00:00",
            },
            {
                "case": "C1",
                "activity": "O_Refused",
                "timestamp": "2020-01-02 00:00:00",
            },
            {
                "case": "C2",
                "activity": "A",
                "timestamp": "2020-01-01 00:00:00",
            },
            {
                "case": "C2",
                "activity": "O_Cancelled",
                "timestamp": "2020-01-02 00:00:00",
            },
            {
                "case": "C3",
                "activity": "O_Cancelled",
                "timestamp": "2020-01-01 00:00:00",
            },
            {
                "case": "C3",
                "activity": "O_Accepted",
                "timestamp": "2020-01-02 00:00:00",
            },
            {
                "case": "C3",
                "activity": "Z",
                "timestamp": "2020-01-03 00:00:00",
            },
            {
                "case": "C4",
                "activity": "W_Assess Potential Fraud",
                "timestamp": "2020-01-01 00:00:00",
                "lifecycle": "complete",
                "resource": "R1",
            },
            {
                "case": "C4",
                "activity": "W_Assess Potential Fraud",
                "timestamp": "2020-01-02 00:00:00",
                "lifecycle": "complete",
                "resource": "R1",
            },
        ]
    )


def test_demo_selects_expected_cases(
    demo_log: pd.DataFrame,
    tmp_path: Path,
) -> None:
    results = run_demo(
        demo_log,
        dataset="synthetic",
        sections={"cases"},
        output_dir=tmp_path,
        max_events=5,
    )

    codes = [result.code for result in results]
    assert codes == [
        "11.7-A",
        "11.7-B",
        "11.7-C",
        "11.7-D",
        "11.7-E",
        "11.15",
        "11.22",
    ]

    by_code = {result.code: result for result in results}
    assert by_code["11.7-A"].n_cases == 4
    assert by_code["11.7-C"].n_cases == 2
    assert by_code["11.7-D"].n_cases == 1
    assert by_code["11.7-E"].n_cases == 1
    assert by_code["11.15"].n_cases == 1
    assert by_code["11.22"].n_cases == 1

    assert _find_c_d_case(results) == "C1"
    assert _first_case(by_code["11.7-E"]) == "C2"
    assert (
        _find_mid_cancel_case(
            demo_log,
            by_code["11.7-E"].case_ids,
        )
        == "C3"
    )
    assert _first_case(by_code["11.15"]) == "C4"
    assert _first_case(by_code["11.22"]) == "C3"


def test_demo_exports_utf8_sig_csv(
    demo_log: pd.DataFrame,
    tmp_path: Path,
) -> None:
    run_demo(
        demo_log,
        dataset="synthetic",
        sections={"export"},
        output_dir=tmp_path,
        max_events=5,
    )

    summary_path = tmp_path / "summary.csv"
    assert summary_path.is_file()
    assert summary_path.read_bytes().startswith(b"\xef\xbb\xbf")

    summary = pd.read_csv(summary_path)
    assert list(summary["code"]) == [
        "11.7-A",
        "11.7-B",
        "11.7-C",
        "11.7-D",
        "11.7-E",
        "11.15",
        "11.22",
    ]

    for name in (
        "11_7_d_cases.csv",
        "11_7_e_cases.csv",
        "11_15_cases.csv",
        "11_22_cases.csv",
    ):
        assert (tmp_path / name).is_file()


def test_parse_sections_rejects_unknown_section() -> None:
    with pytest.raises(SystemExit):
        _parse_sections("tidak-ada")


def test_normalize_contract_adds_order_and_sorts() -> None:
    raw = pd.DataFrame(
        {
            config.CASE_ID: ["C1", "C1", "C2"],
            config.ACTIVITY: ["B", "A", "A"],
            config.TIMESTAMP: [
                "2020-01-02",
                "2020-01-01",
                "2020-01-01",
            ],
        }
    )

    normalized = _normalize_contract(raw)

    assert config.ORDER in normalized.columns
    assert normalized[config.CASE_ID].tolist() == ["C1", "C1", "C2"]
    assert normalized[config.ACTIVITY].tolist() == ["A", "B", "A"]
    assert normalized[config.ORDER].tolist() == [1, 0, 2]
