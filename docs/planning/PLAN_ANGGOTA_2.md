# Anggota 2 — Exercise 11.7 A, B, C + `filter_contains`

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Menyediakan filter `contains` yang menghitung case sekali, lalu menjawab 11.7 A (total case), B (mean cycle time), dan C (successful cases + mean cycle time).

**Architecture:** `filter_contains` mengembalikan daftar case ID unik. `run_abc` memakai `case_durations`/`mean_cycle_days` dari A1 dan membungkus hasil dalam `AnalysisResult`. `run_11_7` menggabungkan hasil A2 dan A3 setelah keduanya merge.

**Tech Stack:** Python 3.11+, pandas 2.x, pytest 8.x.

**Spec:** `C:\Users\akmal\.opencode\plan\PRD_BPIC17_Tahap1.md`

**Global Constraints:** Lihat `PLAN_BPIC17_Tahap1.md`. Case dihitung sekali; cycle time dari trace utuh; tidak ada jawaban hard-coded.

**Review Focus:**
1. `O_Accepted` dua kali dalam satu case dihitung sekali.
2. Mean cycle time C memakai trace utuh, bukan event `O_Accepted` saja.
3. A dan B tidak memakai denominator yang salah.
4. `run_11_7` tidak menduplikasi kode A/B/C/D/E.
5. Log kosong tidak crash.

---

### Task A2.1: `filters_contains.py`

**Files:**
- Modify: `src/bpic17/core/filters_contains.py`
- Test: `tests/test_ex_11_7_abc.py` (bagian filter)

**Interfaces:**
- Consumes: `config.ACTIVITY`, `config.CASE_ID`.
- Produces: `filter_contains(df: pd.DataFrame, activity: str) -> list[str]`.

- [ ] **Step 1: Tulis test filter**

`tests/test_ex_11_7_abc.py` minimal:
```python
from bpic17.core.filters_contains import filter_contains
from tests.helpers import make_log


def test_filter_contains_counts_case_once():
    df = make_log(
        [
            {"case": "C1", "activity": "O_Accepted", "timestamp": "2020-01-01 00:00:00"},
            {"case": "C1", "activity": "O_Accepted", "timestamp": "2020-01-02 00:00:00"},
            {"case": "C2", "activity": "A", "timestamp": "2020-01-01 00:00:00"},
        ]
    )
    assert filter_contains(df, "O_Accepted") == ["C1"]


def test_filter_contains_empty_log():
    assert filter_contains(make_log([]), "O_Accepted") == []
```

Tambahan:
- `test_filter_contains_strips_activity_whitespace`
- `test_filter_contains_does_not_modify_input`
- `test_filter_contains_unknown_activity_returns_empty`

- [ ] **Step 2: Jalankan test, pastikan gagal**

Run:
```powershell
pytest tests/test_ex_11_7_abc.py -v
```

Expected: FAIL karena stub.

- [ ] **Step 3: Implementasikan filter**

Ketentuan:
- Normalisasi activity dengan `.strip()` dan pencocokan case-insensitive bila perlu.
- `df.loc[mask, CASE_ID].dropna().unique().tolist()`.
- Jangan mengubah df masukan; jangan membuang event.
- Kembalikan list case ID unik.

- [ ] **Step 4: Jalankan test**

Run:
```powershell
pytest tests/test_ex_11_7_abc.py -v
```

Expected: PASS untuk test filter.

- [ ] **Step 5: Commit**

```powershell
git add src/bpic17/core/filters_contains.py tests/test_ex_11_7_abc.py
git commit -m "feat(filters): add case-level contains filter"
```

---

### Task A2.2: `ex_11_7_abc.py` — A, B, C

**Files:**
- Modify: `src/bpic17/analysis/ex_11_7_abc.py`
- Test: `tests/test_ex_11_7_abc.py`

**Interfaces:**
- Consumes: `filter_contains`, `case_durations`, `mean_cycle_days`, `AnalysisResult`.
- Produces: `run_abc(df: pd.DataFrame) -> list[AnalysisResult]` dengan urutan `[11.7-A, 11.7-B, 11.7-C]`.

- [ ] **Step 1: Tulis test A/B/C**

Tambahkan:
```python
from bpic17.analysis.ex_11_7_abc import run_abc


def test_run_abc_total_and_mean():
    df = make_log(
        [
            {"case": "C1", "activity": "A", "timestamp": "2020-01-01 00:00:00"},
            {"case": "C1", "activity": "B", "timestamp": "2020-01-03 00:00:00"},
            {"case": "C2", "activity": "A", "timestamp": "2020-01-01 00:00:00"},
            {"case": "C2", "activity": "B", "timestamp": "2020-01-02 00:00:00"},
        ]
    )
    results = run_abc(df)
    assert [r.code for r in results] == ["11.7-A", "11.7-B", "11.7-C"]
    assert results[0].n_cases == 2
    assert results[1].mean_cycle_days == 1.5


def test_run_abc_successful_counts_case_once():
    df = make_log(
        [
            {"case": "C1", "activity": "O_Accepted", "timestamp": "2020-01-01 00:00:00"},
            {"case": "C1", "activity": "O_Accepted", "timestamp": "2020-01-02 00:00:00"},
            {"case": "C2", "activity": "A", "timestamp": "2020-01-01 00:00:00"},
        ]
    )
    result = run_abc(df)[2]
    assert result.n_cases == 1
    assert result.case_ids == ["C1"]
```

Tambahan:
- `test_run_abc_empty_log`
- `test_run_abc_c_mean_uses_full_trace`
- `test_run_abc_c_evidence_has_trigger_role`
- `test_run_abc_denominator_is_all_cases`

- [ ] **Step 2: Jalankan test, pastikan gagal**

Run:
```powershell
pytest tests/test_ex_11_7_abc.py -v
```

Expected: FAIL pada `run_abc`.

- [ ] **Step 3: Implementasikan `run_abc`**

Ketentuan:
- A: `n_cases = df[CASE_ID].nunique()`, `denominator` sama, `percentage = 100.0`, `mean_cycle_days = None`, `case_ids` = semua case ID.
- B: `n_cases` = total case, `mean_cycle_days = mean_cycle_days(df)`, `percentage = None`.
- C: `case_ids = filter_contains(df, ACT_O_ACCEPTED)`, `n_cases = len(case_ids)`, `mean_cycle_days = mean_cycle_days(df, case_ids)`, `percentage = n_cases / denominator * 100`.
- Evidence C: semua event `O_Accepted` untuk case terpilih, kolom evidence baku, `role="trigger"`.
- `notes` C: jelaskan bahwa case dihitung sekali dan cycle time dari trace utuh.
- Log kosong: `percentage=None`, `mean_cycle_days=None`, `case_ids=[]`.

- [ ] **Step 4: Jalankan test**

Run:
```powershell
pytest tests/test_ex_11_7_abc.py -v
```

Expected: PASS.

- [ ] **Step 5: Commit**

```powershell
git add src/bpic17/analysis/ex_11_7_abc.py tests/test_ex_11_7_abc.py
git commit -m "feat(ex_11_7_abc): add total, mean cycle time, and successful cases"
```

---

### Task A2.3: `ex_11_7.py` — penggabung A–E

**Files:**
- Modify: `src/bpic17/analysis/ex_11_7.py`
- Test: `tests/test_ex_11_7_abc.py` (test penggabung)

**Interfaces:**
- Consumes: `run_abc` (A2), `run_de` (A3).
- Produces: `run_11_7(df: pd.DataFrame) -> list[AnalysisResult]` dengan urutan `[11.7-A, 11.7-B, 11.7-C, 11.7-D, 11.7-E]`.

- [ ] **Step 1: Tulis test penggabung**

```python
from bpic17.analysis.ex_11_7 import run_11_7


def test_run_11_7_combines_abc_and_de():
    df = make_log(
        [
            {"case": "C1", "activity": "O_Accepted", "timestamp": "2020-01-01 00:00:00"},
            {"case": "C1", "activity": "O_Cancelled", "timestamp": "2020-01-02 00:00:00"},
            {"case": "C2", "activity": "O_Refused", "timestamp": "2020-01-01 00:00:00"},
        ]
    )
    results = run_11_7(df)
    assert [r.code for r in results] == [
        "11.7-A", "11.7-B", "11.7-C", "11.7-D", "11.7-E"
    ]
```

- [ ] **Step 2: Jalankan test, pastikan gagal**

Run:
```powershell
pytest tests/test_ex_11_7_abc.py::test_run_11_7_combines_abc_and_de -v
```

Expected: FAIL karena `run_de` belum ada/merge.

- [ ] **Step 3: Implementasikan penggabung**

```python
def run_11_7(df):
    return run_abc(df) + run_de(df)
```

Jangan menduplikasi logika A–E. Tunggu `run_de` dari A3 merge; gunakan stub sementara hanya jika perlu.

- [ ] **Step 4: Jalankan test**

Run:
```powershell
pytest tests/test_ex_11_7_abc.py -v
```

Expected: PASS setelah `run_de` tersedia.

- [ ] **Step 5: Commit**

```powershell
git add src/bpic17/analysis/ex_11_7.py tests/test_ex_11_7_abc.py
git commit -m "feat(ex_11_7): combine A-E analyses"
```

---

### Task A2.4: Validasi BPIC17 dan dokumentasi kontribusi

**Files:**
- Modify: `docs/laporan/kontribusi/anggota2.md`
- Verify: `tests/test_bpic17_reference.py` (owned by A5; A2 hanya menyediakan nilai acuan)

- [ ] **Step 1: Jalankan validasi BPIC17**

Jika `data/BPIC17.xes` tersedia:
```powershell
pytest tests/test_ex_11_7_abc.py -v
python -c "from bpic17.core.loader import load_xes; from bpic17.analysis.ex_11_7_abc import run_abc; df, info = load_xes('data/BPIC17.xes'); [print(r.code, r.n_cases, r.mean_cycle_days) for r in run_abc(df)]"
```

Expected:
- A = 31.509
- B ≈ 21,9 hari
- C = 17.228 case; ≈ 18,1 hari

Jika berbeda, catat kemungkinan penyebab: lifecycle, duplikasi case, timestamp, atau denominator.

- [ ] **Step 2: Tulis `docs/laporan/kontribusi/anggota2.md`**

Isi: file yang dikerjakan, tes yang ditulis, hasil BPIC17, kendala, dan review yang dilakukan.

- [ ] **Step 3: Commit**

```powershell
git add docs/laporan/kontribusi/anggota2.md
git commit -m "docs(anggota2): add contribution notes and BPIC17 validation"
```

---

## Definition of Done

- `pytest tests/test_ex_11_7_abc.py -v` lulus.
- `filter_contains` menghitung case sekali.
- A/B/C menghasilkan `AnalysisResult` lengkap.
- `run_11_7` menggabungkan A–E tanpa duplikasi logika.
- BPIC17 A/B/C mendekati acuan; selisih dijelaskan.
- PR direview dan merge ke `main`.
