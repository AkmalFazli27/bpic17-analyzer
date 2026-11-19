# Anggota 1 — Data & Core Engine + Exercise 11.22

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Menyediakan fondasi data (models, config, loader, durations, overview) dan analisis 11.22 yang dipakai seluruh aplikasi.

**Architecture:** Loader membaca XES dengan PM4Py, menambahkan `_order`, memvalidasi kolom, dan mengembalikan DataFrame kontrak. Durasi dan overview dihitung dengan pandas. 11.22 memakai urutan `(timestamp, _order)` dan aturan `eventually follows` level case.

**Tech Stack:** Python 3.11+, PM4Py 2.7.x, pandas 2.x, pytest 8.x.

**Spec:** `C:\Users\akmal\.opencode\plan\PRD_BPIC17_Tahap1.md`

**Global Constraints:** Lihat `PLAN_BPIC17_Tahap1.md`. Tidak ada jawaban hard-coded; semua agregat level case; cycle time dari trace utuh; urutan memakai `_order`.

**Review Focus:**
1. Case dihitung per event, bukan per case.
2. Cycle time dihitung dari event yang sudah difilter.
3. Urutan timestamp sama tidak stabil.
4. Persentase memakai denominator yang salah.
5. `python main.py` gagal karena `src` tidak ada di `sys.path`.

---

### Task A1.1: Finalisasi `models.py` dan `config.py`

**Files:**
- Modify: `src/bpic17/models.py`
- Modify: `src/bpic17/config.py`
- Verify: `tests/test_contract.py` (owned by A5; jangan edit tanpa A5)

**Interfaces:**
- Consumes: scaffold dari Task 0.
- Produces: `AnalysisResult`, `LogInfo`, `ValidationReport`, `OverviewStats`, konstanta kolom/aktivitas/lifecycle.

- [ ] **Step 1: Verifikasi test kontrak yang disediakan A5**

Jika ada assertion yang kurang, minta A5 menambahkannya; A1 tidak mengedit file ini.

`tests/test_contract.py` harus memuat:
```python
from bpic17.models import AnalysisResult, LogInfo, ValidationReport


def test_analysis_result_has_details():
    fields = AnalysisResult.__dataclass_fields__
    assert "details" in fields
    assert "evidence" in fields
    assert "case_ids" in fields


def test_config_constants_exist():
    from bpic17 import config
    assert config.CASE_ID == "case:concept:name"
    assert config.ACT_O_ACCEPTED == "O_Accepted"
    assert config.ACT_O_REFUSED == "O_Refused"
    assert config.ACT_O_CANCELLED == "O_Cancelled"
    assert config.LIFECYCLE_COMPLETE == "complete"
```

- [ ] **Step 2: Jalankan test, pastikan gagal jika ada field hilang**

Run:
```powershell
pytest tests/test_contract.py -v
```

Expected: PASS setelah scaffold; FAIL jika `details` atau konstanta belum ada.

- [ ] **Step 3: Lengkapi `models.py` dan `config.py`**

Pastikan `AnalysisResult` memakai `details: dict[str, Any] = field(default_factory=dict)` dan `OverviewStats` tersedia. Pastikan `EVIDENCE_COLUMNS` ada di `config.py`.

- [ ] **Step 4: Jalankan test**

Run:
```powershell
pytest tests/test_contract.py -v
```

Expected: PASS.

- [ ] **Step 5: Commit**

```powershell
git add src/bpic17/models.py src/bpic17/config.py
git commit -m "feat(core): finalize AnalysisResult and config contracts"
```

---

### Task A1.2: `loader.py` — impor, validasi, `_order`

**Files:**
- Modify: `src/bpic17/core/loader.py`
- Test: `tests/test_loader.py`

**Interfaces:**
- Consumes: `LogInfo`, `ValidationReport`, `config`.
- Produces: `load_xes(path: str, progress_cb=None) -> tuple[pd.DataFrame, LogInfo]`; `validate_log(df: pd.DataFrame) -> ValidationReport`.

- [ ] **Step 1: Tulis test loader**

`tests/test_loader.py` minimal:
```python
import pandas as pd
import pytest

from bpic17.core.loader import load_xes, validate_log
from tests.helpers import make_log


def test_load_xes_rejects_non_xes(tmp_path):
    path = tmp_path / "not_xes.txt"
    path.write_text("hello")
    with pytest.raises(ValueError, match="XES"):
        load_xes(str(path))


def test_validate_log_missing_required_column():
    df = make_log([{"case": "C1", "activity": "A", "timestamp": "2020-01-01"}])
    report = validate_log(df.drop(columns=["concept:name"]))
    assert report.is_valid is False
    assert "concept:name" in report.missing_required


def test_validate_log_accepts_contract_log():
    df = make_log([{"case": "C1", "activity": "A", "timestamp": "2020-01-01"}])
    report = validate_log(df)
    assert report.is_valid is True
```

Tambahan yang wajib:
- `test_load_xes_adds_order_and_sorts` — `_order` ada dan urutan `(case, timestamp, _order)` benar.
- `test_load_xes_preserves_ties_with_order` — dua event timestamp sama, urutan mengikuti `_order`.
- `test_validate_log_missing_optional_columns_warns` — tanpa lifecycle/resource, warning tapi valid.
- `test_validate_log_invalid_timestamp_errors` — timestamp tidak terbaca.

- [ ] **Step 2: Jalankan test, pastikan gagal**

Run:
```powershell
pytest tests/test_loader.py -v
```

Expected: FAIL karena stub `NotImplementedError`.

- [ ] **Step 3: Implementasikan loader**

Ketentuan:
- `load_xes` membaca dengan `pm4py.read_xes`.
- Jika hasilnya EventLog, konversi ke DataFrame; jika sudah DataFrame, pakai langsung.
- Tambah `_order` dari urutan baris asli.
- Normalisasi timestamp dengan `pd.to_datetime(..., utc=True)` atau konsisten timezone-aware.
- Urutkan `(case:concept:name, time:timestamp, _order)`.
- Panggil `progress_cb` di awal dan akhir jika diberikan.
- `validate_log` mengembalikan `ValidationReport` dengan `missing_required` dan `missing_optional`.
- Pesan error bahasa Indonesia dan jelas.

- [ ] **Step 4: Jalankan test**

Run:
```powershell
pytest tests/test_loader.py -v
```

Expected: PASS.

- [ ] **Step 5: Commit**

```powershell
git add src/bpic17/core/loader.py tests/test_loader.py
git commit -m "feat(core): add XES loader with validation and stable order"
```

---

### Task A1.3: `durations.py` — case duration dan mean cycle time

**Files:**
- Modify: `src/bpic17/core/durations.py`
- Test: `tests/test_durations.py`

**Interfaces:**
- Consumes: DataFrame kontrak.
- Produces: `case_durations(df) -> pd.Series` (index case ID, nilai Timedelta); `mean_cycle_days(df, case_ids=None) -> float | None`.

- [ ] **Step 1: Tulis test durasi**

`tests/test_durations.py` minimal:
```python
import pandas as pd

from bpic17.core.durations import case_durations, mean_cycle_days
from tests.helpers import make_log


def test_case_durations_simple():
    df = make_log(
        [
            {"case": "C1", "activity": "A", "timestamp": "2020-01-01 00:00:00"},
            {"case": "C1", "activity": "B", "timestamp": "2020-01-03 00:00:00"},
            {"case": "C2", "activity": "A", "timestamp": "2020-01-01 00:00:00"},
            {"case": "C2", "activity": "B", "timestamp": "2020-01-02 00:00:00"},
        ]
    )
    durations = case_durations(df)
    assert durations["C1"] == pd.Timedelta(days=2)
    assert durations["C2"] == pd.Timedelta(days=1)


def test_mean_cycle_days_all_and_selected():
    df = make_log(
        [
            {"case": "C1", "activity": "A", "timestamp": "2020-01-01 00:00:00"},
            {"case": "C1", "activity": "B", "timestamp": "2020-01-03 00:00:00"},
            {"case": "C2", "activity": "A", "timestamp": "2020-01-01 00:00:00"},
            {"case": "C2", "activity": "B", "timestamp": "2020-01-02 00:00:00"},
        ]
    )
    assert mean_cycle_days(df) == 1.5
    assert mean_cycle_days(df, ["C1"]) == 2.0
    assert mean_cycle_days(df, []) is None
```

Tambahan:
- `test_case_durations_single_event_is_zero`
- `test_case_durations_uses_min_max_not_filtered_events`
- `test_mean_cycle_days_unknown_case_returns_none`

- [ ] **Step 2: Jalankan test, pastikan gagal**

Run:
```powershell
pytest tests/test_durations.py -v
```

Expected: FAIL karena stub.

- [ ] **Step 3: Implementasikan durations**

Gunakan `groupby(CASE_ID)[TIMESTAMP].agg(["min", "max"])`, hitung `max - min`, kembalikan Series. `mean_cycle_days` memfilter index case ID, hitung `total_seconds() / 86400`, kembalikan `float` atau `None` jika kosong.

- [ ] **Step 4: Jalankan test**

Run:
```powershell
pytest tests/test_durations.py -v
```

Expected: PASS.

- [ ] **Step 5: Commit**

```powershell
git add src/bpic17/core/durations.py tests/test_durations.py
git commit -m "feat(core): add case durations and mean cycle time"
```

---

### Task A1.4: `overview.py` — statistik dasar

**Files:**
- Modify: `src/bpic17/core/overview.py`
- Test: `tests/test_overview.py`

**Interfaces:**
- Consumes: `OverviewStats`, `case_durations`, `mean_cycle_days`.
- Produces: `build_overview(df: pd.DataFrame) -> OverviewStats`.

- [ ] **Step 1: Tulis test overview**

`tests/test_overview.py`:
```python
from bpic17.core.overview import build_overview
from tests.helpers import make_log


def test_overview_counts_and_range():
    df = make_log(
        [
            {"case": "C1", "activity": "A", "timestamp": "2020-01-01 00:00:00"},
            {"case": "C1", "activity": "B", "timestamp": "2020-01-03 00:00:00"},
            {"case": "C2", "activity": "A", "timestamp": "2020-01-02 00:00:00"},
        ]
    )
    stats = build_overview(df)
    assert stats.n_cases == 2
    assert stats.n_events == 3
    assert stats.activity_counts["A"] == 2
    assert stats.mean_cycle_days == 1.5
```

Tambahan:
- `test_overview_empty_log`
- `test_overview_case_duration_table_columns`

- [ ] **Step 2: Jalankan test, pastikan gagal**

Run:
```powershell
pytest tests/test_overview.py -v
```

Expected: FAIL.

- [ ] **Step 3: Implementasikan overview**

Hitung total case, total event, `value_counts` activity, min/max timestamp, `mean_cycle_days`, dan DataFrame `case_id`/`duration_days`. Pastikan log kosong tidak crash.

- [ ] **Step 4: Jalankan test**

Run:
```powershell
pytest tests/test_overview.py -v
```

Expected: PASS.

- [ ] **Step 5: Commit**

```powershell
git add src/bpic17/core/overview.py tests/test_overview.py
git commit -m "feat(core): add overview statistics"
```

---

### Task A1.5: `ex_11_22.py` — eventually follows level case

**Files:**
- Modify: `src/bpic17/analysis/ex_11_22.py`
- Test: `tests/test_ex_11_22.py`

**Interfaces:**
- Consumes: `AnalysisResult`, `mean_cycle_days`, `config`.
- Produces: `run_11_22(df: pd.DataFrame) -> AnalysisResult`.

- [ ] **Step 1: Tulis test 11.22**

`tests/test_ex_11_22.py` minimal:
```python
from bpic17.analysis.ex_11_22 import run_11_22
from tests.helpers import make_log


def test_cancel_then_other_then_accept_passes():
    df = make_log(
        [
            {"case": "C1", "activity": "O_Cancelled", "timestamp": "2020-01-01 00:00:00"},
            {"case": "C1", "activity": "A", "timestamp": "2020-01-02 00:00:00"},
            {"case": "C1", "activity": "O_Accepted", "timestamp": "2020-01-03 00:00:00"},
        ]
    )
    result = run_11_22(df)
    assert result.n_cases == 1
    assert result.case_ids == ["C1"]


def test_accept_before_cancel_fails():
    df = make_log(
        [
            {"case": "C1", "activity": "O_Accepted", "timestamp": "2020-01-01 00:00:00"},
            {"case": "C1", "activity": "O_Cancelled", "timestamp": "2020-01-02 00:00:00"},
        ]
    )
    result = run_11_22(df)
    assert result.n_cases == 0
```

Tambahan wajib:
- `test_cancel_at_end_fails`
- `test_multiple_accepts_case_counted_once`
- `test_evidence_contains_trigger_and_match`
- `test_percentage_uses_active_log_denominator`

- [ ] **Step 2: Jalankan test, pastikan gagal**

Run:
```powershell
pytest tests/test_ex_11_22.py -v
```

Expected: FAIL.

- [ ] **Step 3: Implementasikan 11.22**

Implementasi vectorized yang disarankan:
- Urutkan per case dengan `(timestamp, _order)`.
- Tandai `is_cancelled` dan `is_accepted`.
- Per case, cari posisi `O_Cancelled` pertama; cek apakah ada `O_Accepted` dengan posisi lebih besar.
- `n_cases` = jumlah case lolos; `denominator` = total case aktif.
- `percentage = n_cases / denominator * 100` jika denominator > 0.
- Evidence: satu pasangan per case, `role="trigger"` untuk `O_Cancelled`, `role="match"` untuk `O_Accepted`.
- `details["pairs"]` berisi `(case_id, i, j)`.
- `notes` menjelaskan bahwa ini level case, bukan level offer, dan bukan 11.7 E.

- [ ] **Step 4: Jalankan test**

Run:
```powershell
pytest tests/test_ex_11_22.py -v
```

Expected: PASS.

- [ ] **Step 5: Commit**

```powershell
git add src/bpic17/analysis/ex_11_22.py tests/test_ex_11_22.py
git commit -m "feat(ex_11_22): add case-level eventually-follows analysis"
```

---

### Task A1.6: Dokumentasi dan validasi BPIC17

**Files:**
- Modify: `docs/definisi_filter.md`
- Modify: `data/README.md`
- Verify: `tests/test_bpic17_reference.py` (owned by A5; A1 hanya menyediakan nilai acuan)

- [ ] **Step 1: Tulis bagian definisi filter**

Isi minimal:
- definisi case, event, cycle time;
- aturan urutan `(case, timestamp, _order)`;
- definisi eventually follows dan rumus persentase 11.22;
- catatan level case vs level offer.

- [ ] **Step 2: Tulis `data/README.md`**

Catat sumber BPIC17 (4TU.ResearchData), nama file, versi/tanggal unduh, dan aturan tidak commit `.xes`.

- [ ] **Step 3: Jalankan validasi BPIC17**

Jika file `data/BPIC17.xes` tersedia:
```powershell
pytest tests/test_ex_11_22.py -v
python -c "from bpic17.core.loader import load_xes; df, info = load_xes('data/BPIC17.xes'); print(info.n_cases, info.n_events)"
```

Expected: jumlah case 31.509; 11.22 menghasilkan count dan percentage tanpa error.

- [ ] **Step 4: Commit**

```powershell
git add docs/definisi_filter.md data/README.md
git commit -m "docs(core): document event ordering and 11.22 definition"
```

---

## Definition of Done

- `pytest tests/test_contract.py tests/test_loader.py tests/test_durations.py tests/test_overview.py tests/test_ex_11_22.py -v` lulus.
- `python main.py` tidak gagal karena import core.
- BPIC17 terbaca 31.509 case; 11.22 menghasilkan count/percentage.
- Tidak ada jawaban hard-coded.
- `docs/definisi_filter.md` dan `data/README.md` terisi.
- PR direview dan merge ke `main`.
