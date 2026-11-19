# Anggota 4 — Exercise 11.15 + Dokumentasi Lifecycle

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Menyediakan helper `get_complete_occurrences` yang dipakai 11.15 dan 11.18, analisis 11.15 complete-only, dokumentasi lifecycle BPIC17, dan review test 11.22.

**Architecture:** Helper memfilter event activity target dengan `lifecycle:transition == "complete"`. `run_11_15` menghitung complete occurrence per case dan meloloskan case dengan ≥2. `docs/lifecycle_bpic17.md` menjelaskan bukti dari data.

**Tech Stack:** Python 3.11+, pandas 2.x, pytest 8.x.

**Spec:** `C:\Users\akmal\.opencode\plan\PRD_BPIC17_Tahap1.md`

**Global Constraints:** Lihat `PLAN_BPIC17_Tahap1.md`. Complete-only; fallback lifecycle dengan warning; case dihitung sekali; cycle time dari trace utuh.

**Review Focus:**
1. `schedule`/`start`/`ate_abort` tidak dihitung complete.
2. Activity name case-insensitive dan spasi dirapikan.
3. `complete_counts` masuk ke `details`, bukan hanya `notes`.
4. Missing lifecycle tidak crash dan memberi warning.
5. Perbandingan 13 vs 20 dijelaskan di notes.

---

### Task A4.1: `get_complete_occurrences` — prioritas hari 0

**Files:**
- Modify: `src/bpic17/core/filters.py`
- Test: `tests/test_ex_11_15.py` (bagian helper)

**Interfaces:**
- Consumes: `config`.
- Produces: `get_complete_occurrences(df: pd.DataFrame, activity: str) -> pd.DataFrame`.

- [ ] **Step 1: Tulis test helper**

`tests/test_ex_11_15.py` minimal:
```python
from bpic17.core.filters import get_complete_occurrences
from tests.helpers import make_log


def test_complete_occurrences_filters_lifecycle():
    df = make_log(
        [
            {"case": "C1", "activity": "W_Assess Potential Fraud",
             "timestamp": "2020-01-01 00:00:00", "lifecycle": "schedule"},
            {"case": "C1", "activity": "W_Assess Potential Fraud",
             "timestamp": "2020-01-02 00:00:00", "lifecycle": "complete"},
            {"case": "C1", "activity": "W_Assess Potential Fraud",
             "timestamp": "2020-01-03 00:00:00", "lifecycle": "ate_abort"},
        ]
    )
    events = get_complete_occurrences(df, "W_Assess Potential Fraud")
    assert len(events) == 1
    assert events.iloc[0]["lifecycle:transition"] == "complete"
```

Tambahan:
- `test_complete_occurrences_case_insensitive_activity`
- `test_complete_occurrences_strips_whitespace`
- `test_complete_occurrences_returns_empty_when_none`
- `test_complete_occurrences_does_not_modify_input`

- [ ] **Step 2: Jalankan test, pastikan gagal**

Run:
```powershell
pytest tests/test_ex_11_15.py -v
```

Expected: FAIL karena stub.

- [ ] **Step 3: Implementasikan helper**

Ketentuan:
- Normalisasi activity dengan `.strip().casefold()`.
- Filter `lifecycle:transition == "complete"` case-insensitive.
- Jika kolom lifecycle tidak ada: kembalikan semua event activity target, dan beri sinyal ke pemanggil (mis. kolom/flag atau fungsi terpisah) agar `run_11_15` bisa menambahkan warning.
- Jangan mengubah df masukan.
- Dokumentasikan signature di docstring; jangan ubah setelah merge.

- [ ] **Step 4: Jalankan test**

Run:
```powershell
pytest tests/test_ex_11_15.py -v
```

Expected: PASS untuk test helper.

- [ ] **Step 5: Commit**

```powershell
git add src/bpic17/core/filters.py tests/test_ex_11_15.py
git commit -m "feat(filters): add complete occurrence helper"
```

---

### Task A4.2: `ex_11_15.py` — repeated complete

**Files:**
- Modify: `src/bpic17/analysis/ex_11_15.py`
- Test: `tests/test_ex_11_15.py`

**Interfaces:**
- Consumes: `get_complete_occurrences`, `mean_cycle_days`, `AnalysisResult`.
- Produces: `run_11_15(df: pd.DataFrame) -> AnalysisResult`.

- [ ] **Step 1: Tulis test 11.15**

Tambahkan:
```python
from bpic17.analysis.ex_11_15 import run_11_15


def test_scheduled_twice_complete_once_fails():
    df = make_log(
        [
            {"case": "C1", "activity": "W_Assess Potential Fraud",
             "timestamp": "2020-01-01 00:00:00", "lifecycle": "schedule"},
            {"case": "C1", "activity": "W_Assess Potential Fraud",
             "timestamp": "2020-01-02 00:00:00", "lifecycle": "schedule"},
            {"case": "C1", "activity": "W_Assess Potential Fraud",
             "timestamp": "2020-01-03 00:00:00", "lifecycle": "complete"},
        ]
    )
    result = run_11_15(df)
    assert result.n_cases == 0


def test_complete_twice_passes():
    df = make_log(
        [
            {"case": "C1", "activity": "W_Assess Potential Fraud",
             "timestamp": "2020-01-01 00:00:00", "lifecycle": "complete"},
            {"case": "C1", "activity": "W_Assess Potential Fraud",
             "timestamp": "2020-01-02 00:00:00", "lifecycle": "complete"},
        ]
    )
    result = run_11_15(df)
    assert result.n_cases == 1
    assert result.details["complete_counts"]["C1"] == 2
```

Tambahan:
- `test_abort_not_counted`
- `test_missing_lifecycle_warns_and_treats_all_as_complete`
- `test_notes_include_disco_comparison`
- `test_evidence_role_complete`

- [ ] **Step 2: Jalankan test, pastikan gagal**

Run:
```powershell
pytest tests/test_ex_11_15.py -v
```

Expected: FAIL pada `run_11_15`.

- [ ] **Step 3: Implementasikan `run_11_15`**

Ketentuan:
- Ambil complete occurrences untuk `W_Assess Potential Fraud`.
- Group by case, hitung `complete_counts`.
- Case lolos jika count ≥ 2.
- `n_cases`, `denominator`, `percentage`, `mean_cycle_days` dari trace utuh.
- Evidence: event complete, `role="complete"`.
- `details["complete_counts"] = {case_id: count}`.
- `notes`: complete-only vs all-event (13 vs 20), dan warning jika lifecycle tidak ada.
- Jika lifecycle tidak ada: semua event activity target dianggap complete, `notes` memberi warning.

- [ ] **Step 4: Jalankan test**

Run:
```powershell
pytest tests/test_ex_11_15.py -v
```

Expected: PASS.

- [ ] **Step 5: Commit**

```powershell
git add src/bpic17/analysis/ex_11_15.py tests/test_ex_11_15.py
git commit -m "feat(ex_11_15): add repeated complete analysis"
```

---

### Task A4.3: Eksplorasi lifecycle dan dokumentasi

**Files:**
- Create: `scripts/explore_lifecycle.py` (opsional, boleh di `notebooks/`)
- Modify: `docs/lifecycle_bpic17.md`

- [ ] **Step 1: Buat skrip eksplorasi**

Skrip mencetak:
- nilai unik `lifecycle:transition`;
- activity yang mengandung `Assess`;
- jumlah event per lifecycle untuk `W_Assess Potential Fraud`;
- contoh 3 case dengan ≥2 complete.

- [ ] **Step 2: Jalankan pada BPIC17**

```powershell
python scripts/explore_lifecycle.py data/BPIC17.xes
```

Catat output di `docs/lifecycle_bpic17.md`.

- [ ] **Step 3: Tulis dokumentasi**

Isi:
- cara mengidentifikasi complete;
- nilai lifecycle yang ditemukan;
- bukti 13 complete-only vs 20 semua status;
- screenshot/jejak case (jika ada);
- catatan resource kosong untuk 11.18.

- [ ] **Step 4: Commit**

```powershell
git add scripts/explore_lifecycle.py docs/lifecycle_bpic17.md
git commit -m "docs(lifecycle): document complete occurrence in BPIC17"
```

---

### Task A4.4: Review test 11.22 dan validasi 11.15

**Files:**
- Review: `tests/test_ex_11_22.py` (owned by A1; jangan edit)
- Modify: `docs/laporan/kontribusi/anggota4.md`

- [ ] **Step 1: Review test 11.22**

Periksa cakupan:
- cancel → activity lain → accept (lolos);
- accept → cancel tanpa accept setelahnya (tidak lolos);
- cancel di akhir (tidak lolos);
- accept dua kali (case dihitung sekali);
- timestamp sama (`_order`);
- denominator/persentase.

Beri komentar/saran ke A1; jangan mengedit file A1 tanpa persetujuan.

- [ ] **Step 2: Validasi BPIC17**

```powershell
pytest tests/test_ex_11_15.py -v
python -c "from bpic17.core.loader import load_xes; from bpic17.analysis.ex_11_15 import run_11_15; df, info = load_xes('data/BPIC17.xes'); r = run_11_15(df); print(r.n_cases, r.details)"
```

Expected: 13 case complete-only; bandingkan dengan 20 versi Disco.

- [ ] **Step 3: Tulis kontribusi**

`docs/laporan/kontribusi/anggota4.md`: file, tes, hasil, review 11.22, kendala.

- [ ] **Step 4: Commit**

```powershell
git add docs/laporan/kontribusi/anggota4.md
git commit -m "docs(anggota4): add contribution notes and 11.15 validation"
```

---

## Definition of Done

- `pytest tests/test_ex_11_15.py -v` lulus.
- `get_complete_occurrences` stabil dan dipakai A5.
- 11.15 complete-only = 13; perbandingan 20 dijelaskan.
- `details["complete_counts"]` tersedia.
- `docs/lifecycle_bpic17.md` terisi dengan bukti.
- Review 11.22 selesai; tidak ada file A1 yang diedit tanpa izin.
- PR direview dan merge ke `main`.
