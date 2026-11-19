# BPIC17 Analyzer — Master Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Membangun aplikasi desktop Python yang mengimpor event log BPIC17 XES, menjawab 11.7 A–E, 11.15, 11.18, dan 11.22 secara dinamis, menampilkan bukti case, dan mengekspor hasil ke CSV.

**Architecture:** PM4Py membaca XES menjadi pandas DataFrame; modul pandas murni menghitung filter level case, durasi, dan bukti event; PySide6 menampilkan hasil lewat worker thread; semua modul memakai kontrak `AnalysisResult` yang sama.

**Tech Stack:** Python 3.11+, PM4Py 2.7.x, pandas 2.x, PySide6 6.x, pytest 8.x.

**Spec:** `C:\Users\akmal\.opencode\plan\PRD_BPIC17_Tahap1.md`

---

## Global Constraints

- Tidak ada angka jawaban hard-coded di kode produksi. Angka acuan hanya untuk test referensi.
- Semua agregat menghitung **case**, bukan event. Satu case dihitung sekali walaupun event pemicu muncul berkali-kali.
- Cycle time selalu dihitung dari trace utuh untuk case terpilih, bukan dari event yang sudah difilter.
- Urutan event selalu `(case:concept:name, time:timestamp, _order)`.
- `complete` berarti `lifecycle:transition == "complete"`. Jika kolom lifecycle tidak ada: beri warning dan anggap semua event complete.
- Resource kosong (`NaN`, `None`, `""`, whitespace) tidak boleh dianggap satu resource yang sama.
- Evidence memakai kolom: `case_id, activity, timestamp, lifecycle, resource, position, role`.
- `AnalysisResult` wajib punya `details: dict[str, Any]`.
- GUI harus bisa dijalankan dengan `python main.py`; notebook tidak boleh menjadi syarat.
- Pin versi dependency yang sudah diuji sebelum pengumpulan.
- Satu file satu owner. Stub wajib memakai signature kontrak yang sama persis.
- Komentar dan dokumentasi berbahasa Indonesia; nama fungsi/variabel berbahasa Inggris.

## Review Focus

1. **Per-event vs per-case** — filter `contains` harus mengembalikan case unik; satu case dengan dua `O_Accepted` tetap dihitung satu.
2. **Cycle time dari event terfilter** — C/D/E dan 11.15/11.18 wajib memakai trace utuh; memfilter event sebelum menghitung durasi akan menghasilkan angka salah.
3. **Lifecycle non-complete** — 11.15/11.18 hanya boleh menghitung `complete`; `schedule`, `start`, `ate_abort` tidak boleh lolos.
4. **Resource kosong** — dua complete dengan `org:resource` kosong tidak boleh dianggap same-resource.
5. **Urutan saat timestamp sama** — 11.7 E dan 11.22 harus memakai `_order`; tanpa itu hasil bisa berubah-ubah.
6. **11.22 level offer vs case** — jawaban utama harus level case; analisis offer-level hanya tambahan berlabel.
7. **Import path** — `python main.py` harus jalan di komputer lain; `src` harus dibootstrap atau dipasang sebagai package.
8. **Denominator/persentase** — denominator adalah seluruh case pada log aktif, bukan jumlah case hasil filter.

---

## Repository Layout

```
bpic17-analyzer/
├── README.md
├── CONTRIBUTING.md
├── requirements.txt
├── pyproject.toml
├── .gitignore
├── main.py
├── data/
│   ├── README.md
│   ├── .gitkeep
│   └── synthetic/
│       ├── .gitkeep
│       ├── edge_accepted_twice.xes
│       ├── edge_cancel_midtrace.xes
│       ├── edge_refused_and_accepted.xes
│       ├── edge_fraud_scheduled_twice.xes
│       ├── edge_fraud_diff_resource.xes
│       ├── edge_fraud_same_resource.xes
│       ├── edge_cancel_then_accepted.xes
│       └── edge_accepted_then_cancel.xes
├── src/bpic17/
│   ├── __init__.py
│   ├── config.py
│   ├── models.py
│   ├── core/
│   │   ├── __init__.py
│   │   ├── loader.py
│   │   ├── overview.py
│   │   ├── durations.py
│   │   ├── filters.py
│   │   ├── filters_contains.py
│   │   └── filters_endpoint.py
│   ├── analysis/
│   │   ├── __init__.py
│   │   ├── ex_11_7.py
│   │   ├── ex_11_7_abc.py
│   │   ├── ex_11_7_de.py
│   │   ├── ex_11_15.py
│   │   ├── ex_11_18.py
│   │   └── ex_11_22.py
│   ├── explorer/
│   │   ├── __init__.py
│   │   └── case_detail.py
│   ├── export/
│   │   ├── __init__.py
│   │   └── exporter.py
│   ├── gui/
│   │   ├── __init__.py
│   │   ├── main_window.py
│   │   ├── workers.py
│   │   ├── widgets/
│   │   │   ├── __init__.py
│   │   │   ├── case_table.py
│   │   │   ├── result_panel.py
│   │   │   └── timeline_view.py
│   │   └── panels/
│   │       ├── __init__.py
│   │       ├── dataset_panel.py
│   │       ├── overview_panel.py
│   │       ├── ex_11_7_panel.py
│   │       ├── ex_11_15_panel.py
│   │       ├── ex_11_18_panel.py
│   │       ├── ex_11_22_panel.py
│   │       ├── explorer_panel.py
│   │       ├── export_panel.py
│   │       └── about_panel.py
│   └── utils/
│       ├── __init__.py
│       └── logging_setup.py
├── tests/
│   ├── __init__.py
│   ├── conftest.py
│   ├── helpers.py
│   ├── test_contract.py
│   ├── test_loader.py
│   ├── test_overview.py
│   ├── test_durations.py
│   ├── test_ex_11_7_abc.py
│   ├── test_ex_11_7_de.py
│   ├── test_ex_11_15.py
│   ├── test_ex_11_18.py
│   ├── test_ex_11_22.py
│   ├── test_exporter.py
│   └── test_bpic17_reference.py
├── notebooks/
│   └── .gitkeep
├── scripts/
│   ├── explore_lifecycle.py
│   └── generate_synthetic_xes.py
├── docs/
│   ├── planning/
│   │   ├── PRD_BPIC17_Tahap1.md
│   │   ├── PLAN_BPIC17_Tahap1.md
│   │   ├── PLAN_ANGGOTA_1.md
│   │   ├── PLAN_ANGGOTA_2.md
│   │   ├── PLAN_ANGGOTA_3.md
│   │   ├── PLAN_ANGGOTA_4.md
│   │   └── PLAN_ANGGOTA_5.md
│   ├── reference/
│   │   ├── Instruksi_Proyek_Tahap_1_Analisis_Soal_BPIC17_PM4Py.pdf
│   │   ├── BPIC-2017.pdf
│   │   └── Pembagian_Tugas_dan_Struktur_Project_BPIC17.md
│   ├── laporan/
│   │   ├── laporan_tahap1.md
│   │   └── kontribusi/
│   │       ├── anggota1.md
│   │       ├── anggota2.md
│   │       ├── anggota3.md
│   │       ├── anggota4.md
│   │       └── anggota5.md
│   ├── disco/
│   │   └── .gitkeep
│   ├── screenshots/
│   │   ├── a1/.gitkeep
│   │   ├── a2/.gitkeep
│   │   ├── a3/.gitkeep
│   │   ├── a4/.gitkeep
│   │   └── a5/.gitkeep
│   ├── requirements_matrix.md
│   ├── definisi_filter.md
│   ├── lifecycle_bpic17.md
│   ├── ui_flow.md
│   └── perbandingan_hasil.md
└── exports/
    └── .gitkeep
```

---

## Task 0: Scaffold Repository and Contracts

**Files:**
- Create: `.gitignore`, `requirements.txt`, `pyproject.toml`, `README.md`, `CONTRIBUTING.md`
- Create: `src/bpic17/config.py`, `src/bpic17/models.py`
- Create: all `__init__.py` files and module stubs
- Create: `tests/helpers.py`, `tests/conftest.py`, `tests/test_contract.py`
- Create: `main.py`
- Create: data/docs/notebooks/exports placeholders

**Interfaces:**
- Produces: `AnalysisResult`, `LogInfo`, `ValidationReport`, `config` constants, `make_log`, and importable stubs for every module signature.
- Consumes: none.

- [ ] **Step 1: Create the repository folder and initialize git**

Run:
```powershell
cd D:\ameng\kuliah\DATMIN\Proyek
mkdir bpic17-analyzer
cd bpic17-analyzer
git init -b main
```

Expected: folder `bpic17-analyzer` exists and `git status` shows an empty repository on branch `main`.

- [ ] **Step 2: Create `.gitignore`**

Create `.gitignore`:
```gitignore
# Python
__pycache__/
*.py[cod]
*.egg-info/
.venv/
venv/
.env

# Data
data/*.xes
data/*.csv
exports/*
!exports/.gitkeep

# Test / coverage
.pytest_cache/
.coverage
htmlcov/

# IDE / OS
.idea/
.vscode/
.DS_Store
Thumbs.db
*.log
```

- [ ] **Step 3: Create `requirements.txt`**

Create `requirements.txt`:
```text
# Pin exact versions after the first clean install on the demo machine.
pm4py>=2.7,<3
pandas>=2.0,<3
PySide6-Essentials>=6.6,<7
pytest>=8.0,<9
```

- [ ] **Step 4: Create `pyproject.toml`**

Create `pyproject.toml`:
```toml
[project]
name = "bpic17-analyzer"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = [
    "pm4py>=2.7,<3",
    "pandas>=2.0,<3",
    "PySide6-Essentials>=6.6,<7",
]

[tool.pytest.ini_options]
pythonpath = ["src"]
testpaths = ["tests"]
addopts = "-ra"
markers = [
    "slow: tests that require the full BPIC17 XES file",
]
```

- [ ] **Step 5: Create `README.md` and `CONTRIBUTING.md`**

Create `README.md` with:
- project description;
- Python 3.11+ requirement;
- install commands (`python -m venv .venv`, activate, `pip install -r requirements.txt`);
- run command (`python main.py`);
- test command (`pytest`);
- dataset source and the rule that `data/*.xes` is not committed;
- folder structure summary;
- team roles and the note that the PDF says 4 members but the group has 5 with dosen approval.

Create `CONTRIBUTING.md` with:
- branch names: `feat/a1-core`, `feat/a2-ex117-abc`, `feat/a3-ex117-de-explorer`, `feat/a4-ex1115`, `feat/a5-gui-ex1118`;
- one file one owner;
- small PRs, one reviewer, `pytest` passes;
- commit style: `feat(scope): ...`, `fix(scope): ...`, `test(scope): ...`, `docs(scope): ...`;
- do not commit `.xes`, `exports/`, `.venv`, `__pycache__`;
- foundation merge order.

- [ ] **Step 6: Create the package structure**

Create all folders and `__init__.py` files exactly as in the Repository Layout. Put `__version__ = "0.1.0"` in `src/bpic17/__init__.py`.

- [ ] **Step 7: Create `src/bpic17/config.py`**

Create `config.py`:
```python
CASE_ID = "case:concept:name"
ACTIVITY = "concept:name"
TIMESTAMP = "time:timestamp"
LIFECYCLE = "lifecycle:transition"
RESOURCE = "org:resource"
ORDER = "_order"

REQUIRED_COLUMNS = [CASE_ID, ACTIVITY, TIMESTAMP]
OPTIONAL_COLUMNS = [LIFECYCLE, RESOURCE]

ACT_O_ACCEPTED = "O_Accepted"
ACT_O_REFUSED = "O_Refused"
ACT_O_CANCELLED = "O_Cancelled"
ACT_W_FRAUD = "W_Assess Potential Fraud"

LIFECYCLE_COMPLETE = "complete"

EVIDENCE_COLUMNS = [
    "case_id",
    "activity",
    "timestamp",
    "lifecycle",
    "resource",
    "position",
    "role",
]
```

- [ ] **Step 8: Create `src/bpic17/models.py`**

Create `models.py`:
```python
from dataclasses import dataclass, field
from typing import Any

import pandas as pd


@dataclass
class AnalysisResult:
    code: str
    title: str
    rule: str
    n_cases: int
    denominator: int
    percentage: float | None
    mean_cycle_days: float | None
    case_ids: list[str]
    evidence: pd.DataFrame | None = None
    notes: list[str] = field(default_factory=list)
    details: dict[str, Any] = field(default_factory=dict)


@dataclass
class LogInfo:
    file_name: str
    status: str
    n_cases: int
    n_events: int
    attributes: list[str]


@dataclass
class ValidationReport:
    is_valid: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    missing_required: list[str] = field(default_factory=list)
    missing_optional: list[str] = field(default_factory=list)


@dataclass
class OverviewStats:
    n_cases: int
    n_events: int
    activity_counts: pd.Series
    start_time: pd.Timestamp | None
    end_time: pd.Timestamp | None
    mean_cycle_days: float | None
    case_durations: pd.DataFrame
```

- [ ] **Step 9: Create module stubs with exact signatures**

Create each file with a docstring and a `raise NotImplementedError("...")` body unless noted:

```python
# core/loader.py
def load_xes(path: str, progress_cb=None) -> tuple[pd.DataFrame, LogInfo]: ...
def validate_log(df: pd.DataFrame) -> ValidationReport: ...

# core/durations.py
def case_durations(df: pd.DataFrame) -> pd.Series: ...
def mean_cycle_days(df: pd.DataFrame, case_ids=None) -> float | None: ...

# core/overview.py
def build_overview(df: pd.DataFrame) -> OverviewStats: ...

# core/filters_contains.py
def filter_contains(df: pd.DataFrame, activity: str) -> list[str]: ...

# core/filters_endpoint.py
def filter_endpoint(df: pd.DataFrame, activity: str) -> list[str]: ...

# core/filters.py
def get_complete_occurrences(df: pd.DataFrame, activity: str) -> pd.DataFrame: ...
# re-export filter_contains dan filter_endpoint

# analysis/ex_11_7_abc.py
def run_abc(df: pd.DataFrame) -> list[AnalysisResult]: ...

# analysis/ex_11_7_de.py
def run_de(df: pd.DataFrame) -> list[AnalysisResult]: ...

# analysis/ex_11_7.py
def run_11_7(df: pd.DataFrame) -> list[AnalysisResult]: ...

# analysis/ex_11_15.py
def run_11_15(df: pd.DataFrame) -> AnalysisResult: ...

# analysis/ex_11_18.py
def run_11_18(df: pd.DataFrame) -> AnalysisResult: ...

# analysis/ex_11_22.py
def run_11_22(df: pd.DataFrame) -> AnalysisResult: ...

# explorer/case_detail.py
def get_case_events(df: pd.DataFrame, case_id: str) -> pd.DataFrame: ...
def search_cases(case_ids: list[str], query: str) -> list[str]: ...
def case_memberships(df: pd.DataFrame, case_id: str, results: list[AnalysisResult]) -> list[str]: ...

# export/exporter.py
def export_summary(results: list[AnalysisResult], path: str) -> None: ...
def export_cases(result: AnalysisResult, path: str, include_evidence: bool = False) -> None: ...
```

For GUI stubs:
- `main_window.py`: `MainWindow(QMainWindow)` with minimal label.
- `workers.py`: `AnalysisWorker(QRunnable)` with `progress`, `finished`, `error` signals.
- each panel: `QWidget` with a placeholder label.
- each widget: minimal `QWidget` placeholder.

- [ ] **Step 10: Create `tests/helpers.py`**

Create `tests/helpers.py`:
```python
import pandas as pd

from bpic17.config import ACTIVITY, CASE_ID, LIFECYCLE, ORDER, RESOURCE, TIMESTAMP


def make_log(events: list[dict]) -> pd.DataFrame:
    """Buat DataFrame log sintetis dengan skema kontrak."""
    rows = []
    for index, event in enumerate(events):
        rows.append(
            {
                CASE_ID: event["case"],
                ACTIVITY: event["activity"],
                TIMESTAMP: pd.Timestamp(event["timestamp"]),
                LIFECYCLE: event.get("lifecycle", "complete"),
                RESOURCE: event.get("resource"),
                ORDER: index,
            }
        )
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    return (
        df.sort_values([CASE_ID, TIMESTAMP, ORDER])
        .reset_index(drop=True)
    )
```

- [ ] **Step 11: Create `tests/conftest.py` and `tests/test_contract.py`**

`conftest.py`:
```python
import pytest

from tests.helpers import make_log


@pytest.fixture
def empty_log():
    return make_log([])


@pytest.fixture
def basic_log():
    return make_log(
        [
            {"case": "C1", "activity": "A", "timestamp": "2020-01-01 09:00:00"},
            {"case": "C1", "activity": "B", "timestamp": "2020-01-02 09:00:00"},
            {"case": "C2", "activity": "A", "timestamp": "2020-01-01 10:00:00"},
        ]
    )
```

`test_contract.py` must assert:
- `AnalysisResult` has fields `code, title, rule, n_cases, denominator, percentage, mean_cycle_days, case_ids, evidence, notes, details`.
- `LogInfo` and `ValidationReport` are importable.
- core/config constants exist.
- every public function is importable and has the expected parameter names.
- `make_log` returns a DataFrame with the raw contract columns.

- [ ] **Step 12: Create `main.py` and run the scaffold**

Create `main.py`:
```python
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

try:
    from PySide6.QtWidgets import QApplication

    from bpic17.gui.main_window import MainWindow
except ImportError as exc:
    print("PySide6 belum terpasang. Jalankan: pip install -r requirements.txt")
    raise SystemExit(1) from exc


def main() -> int:
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
```

Run:
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pytest -q
python main.py
```

Expected: `pytest` passes contract tests; `python main.py` opens a minimal window.

- [ ] **Step 13: Add data/docs placeholders and copy references**

Create:
- `data/README.md` (source/version of BPIC17, do not commit `.xes`);
- `data/.gitkeep`, `data/synthetic/.gitkeep`, `notebooks/.gitkeep`, `exports/.gitkeep`;
- `docs/planning/` and copy the 7 plan files;
- `docs/reference/` and copy the two PDFs and the original `.md`;
- `docs/laporan/`, `docs/laporan/kontribusi/`, `docs/disco/`, `docs/screenshots/a1..a5/` with `.gitkeep`;
- empty docs files: `requirements_matrix.md`, `definisi_filter.md`, `lifecycle_bpic17.md`, `ui_flow.md`, `perbandingan_hasil.md`.

- [ ] **Step 14: Commit the scaffold**

Run:
```powershell
git add .
git commit -m "chore: scaffold bpic17-analyzer with contracts, stubs, and tests"
```

- [ ] **Step 15: Create member branches**

Run:
```powershell
git branch feat/a1-core
git branch feat/a2-ex117-abc
git branch feat/a3-ex117-de-explorer
git branch feat/a4-ex1115
git branch feat/a5-gui-ex1118
```

- [ ] **Step 16: Push to remote**

Create an empty private repository on GitHub/GitLab, add all members as collaborators, then:
```powershell
git remote add origin <URL>
git push -u origin main
git push origin --all
```

Expected: `main` and all five branches exist on the remote.

---

## Task 1: Contract Tests Are the Gate

**Files:**
- Test: `tests/test_contract.py`

**Interfaces:**
- Consumes: all stubs and dataclasses from Task 0.
- Produces: a failing test suite if any signature or field drifts.

- [ ] **Step 1: Run the contract tests**

Run:
```powershell
pytest tests/test_contract.py -v
```

Expected: PASS. If a field or signature is missing, fix the contract before any member starts.

- [ ] **Step 2: Commit any contract fix**

```powershell
git add src/bpic17 tests/test_contract.py
git commit -m "fix(contract): align stubs with AnalysisResult contract"
```

---

## Task 2: Foundation Merge Order

**Files:**
- Merge order: A1 `models.py`/`config.py`/`loader.py`/`durations.py`, A4 `core/filters.py`, A5 `tests/helpers.py`/`conftest.py`.

- [ ] **Step 1: A1 merges the core contract and basic loader/durations**
- [ ] **Step 2: A4 merges `get_complete_occurrences`**
- [ ] **Step 3: A5 merges `tests/helpers.py` and `conftest.py`**
- [ ] **Step 4: A2, A3, A5 pull `main` and replace stubs with real imports**

Expected: no member is blocked; stubs are replaced without changing signatures.

---

## Task 3: Integration Order

- [ ] **Step 1: A1** — `loader`, `durations`, `overview`, `ex_11_22`
- [ ] **Step 2: A2** — `filters_contains`, `ex_11_7_abc`
- [ ] **Step 3: A3** — `filters_endpoint`, `ex_11_7_de`
- [ ] **Step 4: A4** — `get_complete_occurrences`, `ex_11_15`
- [ ] **Step 5: A2** — `ex_11_7` combiner after A3 merges
- [ ] **Step 6: A5** — `ex_11_18`
- [ ] **Step 7: A3** — `case_detail`, `exporter`
- [ ] **Step 8: A5** — GUI integration, workers, main window, panels
- [ ] **Step 9: A5** — `test_bpic17_reference`, README, requirements, docs
- [ ] **Step 10: All** — run `pytest`, import BPIC17, demo checklist

---

## Task 4: Release and Demo

- [ ] **Step 1: Run the full test suite**

```powershell
pytest -q
```

Expected: all non-slow tests pass; slow reference test runs if `data/BPIC17.xes` exists.

- [ ] **Step 2: Run the app on a clean machine/venv**

```powershell
pip install -r requirements.txt
python main.py
```

Expected: app opens; import BPIC17; all panels work.

- [ ] **Step 3: Verify the eight answers**

Check 11.7 A–E, 11.15, 11.18, 11.22 against the reference values in the PRD. Record differences in `docs/perbandingan_hasil.md`.

- [ ] **Step 4: Verify evidence and export**

For 11.15, 11.18, 11.22: open a case, inspect the timeline, export CSV, reopen in Excel.

- [ ] **Step 5: Tag the release**

```powershell
git tag v1.0.0
git push origin v1.0.0
```

- [ ] **Step 6: Prepare the demo**

Show: import XES → overview → 11.7 A–E → 11.15 → 11.18 → 11.22 → Case Explorer → export → synthetic edge cases.

---

## Execution Handoff

Plan complete. Per-member plans:

- `PLAN_ANGGOTA_1.md`
- `PLAN_ANGGOTA_2.md`
- `PLAN_ANGGOTA_3.md`
- `PLAN_ANGGOTA_4.md`
- `PLAN_ANGGOTA_5.md`

Recommended execution for the scaffold: **Native** — one agent creates the repo, contract files, stubs, and branch structure, then each member executes their own plan. For the module work, each member uses their own plan and branch.
