# Anggota 3 — Exercise 11.7 D, E + Case Explorer & Ekspor

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Menyediakan filter endpoint, jawaban 11.7 D–E, Case Explorer, dan ekspor CSV yang bisa ditelusuri ke case ID.

**Architecture:** `filter_endpoint` memilih case berdasarkan event terakhir pada urutan `(timestamp, _order)`. `run_de` memakai `filter_contains` dari A2 dan `mean_cycle_days` dari A1. `case_detail` dan `exporter` bekerja dari `AnalysisResult` dan DataFrame kontrak.

**Tech Stack:** Python 3.11+, pandas 2.x, pytest 8.x.

**Spec:** `C:\Users\akmal\.opencode\plan\PRD_BPIC17_Tahap1.md`

**Global Constraints:** Lihat `PLAN_BPIC17_Tahap1.md`. Case dihitung sekali; cycle time dari trace utuh; endpoint memakai `_order`; ekspor `utf-8-sig`.

**Review Focus:**
1. `O_Cancelled` di tengah tidak boleh dianggap canceled.
2. `O_Refused` dan `O_Accepted` tidak boleh dipaksa eksklusif.
3. Endpoint harus memakai `_order` saat timestamp sama.
4. CSV harus bisa dibuka di Excel dan memuat aturan/denominator.
5. Case Explorer harus menampilkan lifecycle/resource jika ada.

---

### Task A3.1: `filters_endpoint.py`

**Files:**
- Modify: `src/bpic17/core/filters_endpoint.py`
- Test: `tests/test_ex_11_7_de.py` (bagian filter)

**Interfaces:**
- Consumes: `config`.
- Produces: `filter_endpoint(df: pd.DataFrame, activity: str) -> list[str]`.

- [ ] **Step 1: Tulis test endpoint**

`tests/test_ex_11_7_de.py` minimal:
```python
from bpic17.core.filters_endpoint import filter_endpoint
from tests.helpers import make_log


def test_endpoint_selects_last_event():
    df = make_log(
        [
            {"case": "C1", "activity": "A", "timestamp": "2020-01-01 00:00:00"},
            {"case": "C1", "activity": "O_Cancelled", "timestamp": "2020-01-02 00:00:00"},
            {"case": "C2", "activity": "O_Cancelled", "timestamp": "2020-01-01 00:00:00"},
            {"case": "C2", "activity": "A", "timestamp": "2020-01-02 00:00:00"},
        ]
    )
    assert filter_endpoint(df, "O_Cancelled") == ["C1"]


def test_endpoint_tie_uses_order():
    df = make_log(
        [
            {"case": "C1", "activity": "O_Cancelled", "timestamp": "2020-01-01 00:00:00"},
            {"case": "C1", "activity": "A", "timestamp": "2020-01-01 00:00:00"},
        ]
    )
    assert filter_endpoint(df, "O_Cancelled") == []
```

Tambahan:
- `test_endpoint_empty_log`
- `test_endpoint_activity_case_insensitive`
- `test_endpoint_does_not_modify_input`

- [ ] **Step 2: Jalankan test, pastikan gagal**

Run:
```powershell
pytest tests/test_ex_11_7_de.py -v
```

Expected: FAIL karena stub.

- [ ] **Step 3: Implementasikan endpoint**

Urutkan `(CASE_ID, TIMESTAMP, ORDER)`, ambil `.groupby(CASE_ID).tail(1)`, filter activity, kembalikan case ID unik. Jangan membuang event dari df asli.

- [ ] **Step 4: Jalankan test**

Run:
```powershell
pytest tests/test_ex_11_7_de.py -v
```

Expected: PASS untuk test filter.

- [ ] **Step 5: Commit**

```powershell
git add src/bpic17/core/filters_endpoint.py tests/test_ex_11_7_de.py
git commit -m "feat(filters): add endpoint filter with stable ordering"
```

---

### Task A3.2: `ex_11_7_de.py` — D dan E

**Files:**
- Modify: `src/bpic17/analysis/ex_11_7_de.py`
- Test: `tests/test_ex_11_7_de.py`

**Interfaces:**
- Consumes: `filter_contains` (A2), `filter_endpoint`, `mean_cycle_days` (A1), `AnalysisResult`.
- Produces: `run_de(df: pd.DataFrame) -> list[AnalysisResult]` dengan urutan `[11.7-D, 11.7-E]`.

- [ ] **Step 1: Tulis test D/E**

Tambahkan:
```python
from bpic17.analysis.ex_11_7_de import run_de


def test_run_de_d_and_e_not_exclusive():
    df = make_log(
        [
            {"case": "C1", "activity": "O_Refused", "timestamp": "2020-01-01 00:00:00"},
            {"case": "C1", "activity": "O_Accepted", "timestamp": "2020-01-02 00:00:00"},
            {"case": "C2", "activity": "O_Cancelled", "timestamp": "2020-01-01 00:00:00"},
            {"case": "C2", "activity": "A", "timestamp": "2020-01-02 00:00:00"},
        ]
    )
    results = run_de(df)
    assert [r.code for r in results] == ["11.7-D", "11.7-E"]
    assert results[0].case_ids == ["C1"]
    assert results[1].case_ids == []
```

Tambahan:
- `test_run_de_e_cancel_last_counts`
- `test_run_de_e_cancel_midtrace_not_counted`
- `test_run_de_mean_uses_full_trace`
- `test_run_de_evidence_role_trigger`

- [ ] **Step 2: Jalankan test, pastikan gagal**

Run:
```powershell
pytest tests/test_ex_11_7_de.py -v
```

Expected: FAIL pada `run_de`.

- [ ] **Step 3: Implementasikan `run_de`**

Ketentuan:
- D: `case_ids = filter_contains(df, ACT_O_REFUSED)`, hitung n, mean, percentage.
- E: `case_ids = filter_endpoint(df, ACT_O_CANCELLED)`, hitung n, mean, percentage.
- Evidence D: semua event `O_Refused` untuk case terpilih.
- Evidence E: event terakhir `O_Cancelled` per case terpilih, `role="trigger"`.
- Notes: C dan D tidak eksklusif; E memeriksa event terakhir, bukan contains.
- Log kosong: aman.

- [ ] **Step 4: Jalankan test**

Run:
```powershell
pytest tests/test_ex_11_7_de.py -v
```

Expected: PASS.

- [ ] **Step 5: Commit**

```powershell
git add src/bpic17/analysis/ex_11_7_de.py tests/test_ex_11_7_de.py
git commit -m "feat(ex_11_7_de): add unsuccessful and canceled case analyses"
```

---

### Task A3.3: `explorer/case_detail.py`

**Files:**
- Modify: `src/bpic17/explorer/case_detail.py`
- Test: `tests/test_exporter.py` (test Case Explorer dan exporter dalam satu file milik A3)

**Interfaces:**
- Consumes: DataFrame kontrak, `AnalysisResult`.
- Produces:
  - `get_case_events(df, case_id) -> pd.DataFrame`
  - `search_cases(case_ids, query) -> list[str]`
  - `case_memberships(df, case_id, results) -> list[str]`

- [ ] **Step 1: Tulis test Case Explorer**

```python
from bpic17.explorer.case_detail import (
    case_memberships, get_case_events, search_cases
)
from bpic17.models import AnalysisResult
from tests.helpers import make_log


def test_get_case_events_sorted():
    df = make_log(
        [
            {"case": "C1", "activity": "B", "timestamp": "2020-01-02 00:00:00"},
            {"case": "C1", "activity": "A", "timestamp": "2020-01-01 00:00:00"},
        ]
    )
    events = get_case_events(df, "C1")
    assert list(events["activity"]) == ["A", "B"]


def test_search_cases_case_insensitive():
    assert search_cases(["Case-1", "OTHER"], "case") == ["Case-1"]


def test_case_memberships_returns_codes():
    result = AnalysisResult(
        code="11.7-C", title="C", rule="r", n_cases=1, denominator=1,
        percentage=100.0, mean_cycle_days=None, case_ids=["C1"]
    )
    assert case_memberships(make_log([]), "C1", [result]) == ["11.7-C"]
```

- [ ] **Step 2: Jalankan test, pastikan gagal**

Run:
```powershell
pytest tests/test_exporter.py -v
```

Expected: FAIL.

- [ ] **Step 3: Implementasikan Case Explorer**

`get_case_events` mengembalikan evidence-schema: `case_id, activity, timestamp, lifecycle, resource, position, role`. Urutkan `(timestamp, _order)`, `position` 0-based. `search_cases` substring case-insensitive. `case_memberships` mengembalikan kode hasil yang memuat case ID.

- [ ] **Step 4: Jalankan test**

Run:
```powershell
pytest tests/test_exporter.py -v
```

Expected: PASS.

- [ ] **Step 5: Commit**

```powershell
git add src/bpic17/explorer/case_detail.py tests/test_exporter.py
git commit -m "feat(explorer): add case events, search, and memberships"
```

---

### Task A3.4: `export/exporter.py`

**Files:**
- Modify: `src/bpic17/export/exporter.py`
- Test: `tests/test_exporter.py`

**Interfaces:**
- Consumes: `AnalysisResult`.
- Produces:
  - `export_summary(results, path) -> None`
  - `export_cases(result, path, include_evidence=False) -> None`

- [ ] **Step 1: Tulis test exporter**

```python
import pandas as pd

from bpic17.export.exporter import export_cases, export_summary
from bpic17.models import AnalysisResult


def make_result():
    return AnalysisResult(
        code="11.7-C", title="Successful", rule="contains O_Accepted",
        n_cases=1, denominator=2, percentage=50.0, mean_cycle_days=1.5,
        case_ids=["C1"]
    )


def test_export_summary_round_trip(tmp_path):
    path = tmp_path / "summary.csv"
    export_summary([make_result()], str(path))
    df = pd.read_csv(path)
    assert df.loc[0, "code"] == "11.7-C"
    assert df.loc[0, "n_cases"] == 1


def test_export_cases_round_trip(tmp_path):
    path = tmp_path / "cases.csv"
    export_cases(make_result(), str(path))
    df = pd.read_csv(path)
    assert "C1" in df["case_id"].astype(str).tolist()
```

Tambahan:
- `test_export_cases_with_evidence`
- `test_export_uses_utf8_sig` (baca bytes awal `\xef\xbb\xbf`)
- `test_export_summary_contains_denominator`

- [ ] **Step 2: Jalankan test, pastikan gagal**

Run:
```powershell
pytest tests/test_exporter.py -v
```

Expected: FAIL.

- [ ] **Step 3: Implementasikan exporter**

Gunakan `pandas.DataFrame.to_csv(path, index=False, encoding="utf-8-sig")`. `export_summary` menulis kolom `code, title, rule, n_cases, denominator, percentage, mean_cycle_days, notes`. `export_cases` menulis minimal `case_id, code, rule, n_cases, denominator`; jika `include_evidence=True`, gabungkan evidence dengan `case_id`. Jangan mengubah result.

- [ ] **Step 4: Jalankan test**

Run:
```powershell
pytest tests/test_exporter.py -v
```

Expected: PASS.

- [ ] **Step 5: Commit**

```powershell
git add src/bpic17/export/exporter.py tests/test_exporter.py
git commit -m "feat(export): add CSV summary and case export"
```

---

### Task A3.5: Validasi BPIC17 dan dokumentasi kontribusi

**Files:**
- Modify: `docs/laporan/kontribusi/anggota3.md`
- Verify: `tests/test_bpic17_reference.py` (owned by A5; A3 hanya menyediakan nilai acuan)

- [ ] **Step 1: Jalankan validasi BPIC17**

Jika `data/BPIC17.xes` tersedia:
```powershell
pytest tests/test_ex_11_7_de.py tests/test_exporter.py -v
python -c "from bpic17.core.loader import load_xes; from bpic17.analysis.ex_11_7_de import run_de; df, info = load_xes('data/BPIC17.xes'); [print(r.code, r.n_cases, r.mean_cycle_days) for r in run_de(df)]"
```

Expected:
- D = 3.720 case; ≈ 16,8 hari
- E = 4.436 case; ≈ 23 hari

- [ ] **Step 2: Tulis `docs/laporan/kontribusi/anggota3.md`**

Isi: file, tes, hasil BPIC17, catatan non-eksklusif C/D, kendala.

- [ ] **Step 3: Commit**

```powershell
git add docs/laporan/kontribusi/anggota3.md
git commit -m "docs(anggota3): add contribution notes and BPIC17 validation"
```

---

## Definition of Done

- `pytest tests/test_ex_11_7_de.py tests/test_exporter.py -v` lulus.
- Endpoint memakai `_order` dan tidak salah menganggap cancel di tengah.
- D dan E menghasilkan `AnalysisResult` lengkap.
- Case Explorer mengembalikan event terurut dengan lifecycle/resource.
- CSV `utf-8-sig`, bisa dibuka di Excel, memuat aturan/denominator.
- BPIC17 D/E mendekati acuan; selisih dijelaskan.
- PR direview dan merge ke `main`.
