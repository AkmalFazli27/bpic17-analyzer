# Anggota 5 — Exercise 11.18 + GUI Lead & Integrator

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Menyediakan analisis 11.18 same-resource, infrastruktur test, GUI PySide6 untuk semua F01–F07, entry point `main.py`, test referensi BPIC17, README, requirements, dan dokumentasi integrasi.

**Architecture:** `run_11_18` memakai `get_complete_occurrences` dari A4, group per `(case, resource)`, dan mengecualikan resource kosong. GUI memakai worker thread generik; panel-panel tipis memanggil fungsi analisis dan menampilkan `AnalysisResult` lewat `result_panel`, `case_table`, dan `timeline_view`.

**Tech Stack:** Python 3.11+, PySide6 6.x, pandas 2.x, pytest 8.x.

**Spec:** `C:\Users\akmal\.opencode\plan\PRD_BPIC17_Tahap1.md`

**Global Constraints:** Lihat `PLAN_BPIC17_Tahap1.md`. GUI tidak boleh freeze; resource kosong tidak dianggap sama; evidence schema baku; `python main.py` harus jalan.

**Review Focus:**
1. Dua complete resource berbeda tidak lolos 11.18.
2. Resource kosong/whitespace tidak dianggap sama.
3. `run_11_18` hanya memakai complete occurrence.
4. GUI melakukan impor/analisis di worker thread.
5. `python main.py` gagal karena `src` path.
6. Tabel 31k case tidak boleh memakai widget per baris tanpa model/pagination.

---

### Task A5.1: Infrastruktur test bersama

**Files:**
- Modify: `tests/helpers.py`
- Modify: `tests/conftest.py`
- Test: `tests/test_contract.py`

**Interfaces:**
- Consumes: `config`, `models`.
- Produces: `make_log(events: list[dict]) -> pd.DataFrame`, fixture dasar.

- [ ] **Step 1: Pastikan `make_log` menghasilkan skema kontrak**

Cek:
- kolom `case:concept:name`, `concept:name`, `time:timestamp`, `lifecycle:transition`, `org:resource`, `_order`;
- urutan `(case, timestamp, _order)`;
- log kosong mengembalikan DataFrame kosong tanpa error.

- [ ] **Step 2: Tambah fixture edge case**

`conftest.py` minimal:
```python
@pytest.fixture
def accepted_twice_log():
    return make_log(
        [
            {"case": "C1", "activity": "O_Accepted", "timestamp": "2020-01-01 00:00:00"},
            {"case": "C1", "activity": "O_Accepted", "timestamp": "2020-01-02 00:00:00"},
        ]
    )


@pytest.fixture
def fraud_same_resource_log():
    return make_log(
        [
            {"case": "C1", "activity": "W_Assess Potential Fraud",
             "timestamp": "2020-01-01 00:00:00", "lifecycle": "complete", "resource": "R1"},
            {"case": "C1", "activity": "W_Assess Potential Fraud",
             "timestamp": "2020-01-02 00:00:00", "lifecycle": "complete", "resource": "R1"},
        ]
    )
```

Tambahan fixture: `fraud_diff_resource_log`, `fraud_empty_resource_log`, `cancel_then_accepted_log`, `same_timestamp_log`.

- [ ] **Step 3: Jalankan test kontrak**

Run:
```powershell
pytest tests/test_contract.py -v
```

Expected: PASS.

- [ ] **Step 4: Commit**

```powershell
git add tests/helpers.py tests/conftest.py
git commit -m "test(infra): add synthetic log builder and fixtures"
```

---

### Task A5.2: `ex_11_18.py` — same-resource complete

**Files:**
- Modify: `src/bpic17/analysis/ex_11_18.py`
- Test: `tests/test_ex_11_18.py`

**Interfaces:**
- Consumes: `get_complete_occurrences` (A4), `mean_cycle_days` (A1), `AnalysisResult`.
- Produces: `run_11_18(df: pd.DataFrame) -> AnalysisResult`.

- [ ] **Step 1: Tulis test 11.18**

`tests/test_ex_11_18.py` minimal:
```python
from bpic17.analysis.ex_11_18 import run_11_18
from tests.helpers import make_log


def test_same_resource_passes():
    df = make_log(
        [
            {"case": "C1", "activity": "W_Assess Potential Fraud",
             "timestamp": "2020-01-01 00:00:00", "lifecycle": "complete", "resource": "R1"},
            {"case": "C1", "activity": "W_Assess Potential Fraud",
             "timestamp": "2020-01-02 00:00:00", "lifecycle": "complete", "resource": "R1"},
        ]
    )
    result = run_11_18(df)
    assert result.n_cases == 1
    assert result.details["resource_counts"]["C1"]["R1"] == 2


def test_diff_resource_fails():
    df = make_log(
        [
            {"case": "C1", "activity": "W_Assess Potential Fraud",
             "timestamp": "2020-01-01 00:00:00", "lifecycle": "complete", "resource": "R1"},
            {"case": "C1", "activity": "W_Assess Potential Fraud",
             "timestamp": "2020-01-02 00:00:00", "lifecycle": "complete", "resource": "R2"},
        ]
    )
    result = run_11_18(df)
    assert result.n_cases == 0


def test_empty_resource_fails():
    df = make_log(
        [
            {"case": "C1", "activity": "W_Assess Potential Fraud",
             "timestamp": "2020-01-01 00:00:00", "lifecycle": "complete", "resource": ""},
            {"case": "C1", "activity": "W_Assess Potential Fraud",
             "timestamp": "2020-01-02 00:00:00", "lifecycle": "complete", "resource": "  "},
        ]
    )
    result = run_11_18(df)
    assert result.n_cases == 0
```

Tambahan:
- `test_three_complete_two_same_resource_passes`
- `test_non_complete_ignored`
- `test_notes_mention_empty_resource_excluded`
- `test_denominator_is_all_cases`

- [ ] **Step 2: Jalankan test, pastikan gagal**

Run:
```powershell
pytest tests/test_ex_11_18.py -v
```

Expected: FAIL.

- [ ] **Step 3: Implementasikan `run_11_18`**

Ketentuan:
- Ambil complete occurrences `W_Assess Potential Fraud`.
- Normalisasi resource: `strip()`, kosong/NaN/None → drop dari grouping; catat jumlahnya di `notes`.
- Group `(case, resource)`, hitung count.
- Case lolos jika ada resource dengan count ≥ 2.
- `n_cases`, `denominator`, `percentage`, `mean_cycle_days` dari trace utuh.
- Evidence: event complete terpilih, `role="complete"`, resource.
- `details["resource_counts"] = {case_id: {resource: count}}`.
- `notes`: complete-only, 3 vs 8, empty resource excluded.

- [ ] **Step 4: Jalankan test**

Run:
```powershell
pytest tests/test_ex_11_18.py -v
```

Expected: PASS.

- [ ] **Step 5: Commit**

```powershell
git add src/bpic17/analysis/ex_11_18.py tests/test_ex_11_18.py
git commit -m "feat(ex_11_18): add same-resource complete analysis"
```

---

### Task A5.3: GUI workers dan main window skeleton

**Files:**
- Modify: `src/bpic17/gui/workers.py`
- Modify: `src/bpic17/gui/main_window.py`
- Test: smoke import

**Interfaces:**
- Consumes: semua `run_*` (setelah merge), `load_xes`.
- Produces: `AnalysisWorker`, `MainWindow`.

- [ ] **Step 1: Buat worker generik**

`workers.py`:
```python
from PySide6.QtCore import QObject, QRunnable, Signal


class WorkerSignals(QObject):
    progress = Signal(int)
    finished = Signal(object)
    error = Signal(str)


class AnalysisWorker(QRunnable):
    def __init__(self, fn, *args, **kwargs):
        super().__init__()
        self.fn = fn
        self.args = args
        self.kwargs = kwargs
        self.signals = WorkerSignals()

    def run(self):
        try:
            result = self.fn(*self.args, **self.kwargs)
        except Exception as exc:  # noqa: BLE001
            self.signals.error.emit(str(exc))
        else:
            self.signals.finished.emit(result)
```

- [ ] **Step 2: Buat `main_window.py` skeleton**

`MainWindow(QMainWindow)` dengan sidebar/tab:
- Dataset, Overview, 11.7, 11.15, 11.18, 11.22, Case Explorer, Export, About.
- Status bar: file aktif, jumlah case/event, status.
- Placeholder panel sampai modul siap.

- [ ] **Step 3: Jalankan smoke test**

```powershell
python -c "from bpic17.gui.main_window import MainWindow; print('ok')"
```

Expected: `ok`.

- [ ] **Step 4: Commit**

```powershell
git add src/bpic17/gui/workers.py src/bpic17/gui/main_window.py
git commit -m "feat(gui): add worker skeleton and main window"
```

---

### Task A5.4: Widgets dan panels

**Files:**
- Modify: `src/bpic17/gui/widgets/result_panel.py`
- Modify: `src/bpic17/gui/widgets/case_table.py`
- Modify: `src/bpic17/gui/widgets/timeline_view.py`
- Modify: `src/bpic17/gui/panels/*.py`

**Interfaces:**
- Consumes: `AnalysisResult`, `case_detail`, `exporter`.
- Produces: panel F01–F07.

- [ ] **Step 1: `result_panel`**

Tampilkan: `code`, `title`, `rule`, `n_cases`, `denominator`, `percentage`, `mean_cycle_days`, `notes`. Jika `details` punya `complete_counts`/`resource_counts`, tampilkan tabel tambahan.

- [ ] **Step 2: `case_table`**

Gunakan `QTableView` + model (bukan `QTableWidget` per baris) untuk 31k case. Kolom: case ID, duration, status kategori. Sediakan pencarian substring case-insensitive.

- [ ] **Step 3: `timeline_view`**

Tampilkan event satu case: timestamp, activity, lifecycle, resource, position. Highlight `role` (`trigger`, `match`, `complete`).

- [ ] **Step 4: Panels**

Buat panel tipis:
- `dataset_panel`: pilih file, impor, progress, info.
- `overview_panel`: metrik + activity table + duration table.
- `ex_11_7_panel`: lima hasil A–E.
- `ex_11_15_panel`: hasil + complete counts + evidence.
- `ex_11_18_panel`: hasil + resource counts + evidence.
- `ex_11_22_panel`: hasil + percentage + pair + timeline.
- `explorer_panel`: cari case, detail, membership.
- `export_panel`: export summary/cases.
- `about_panel`: versi Python, PM4Py, pandas, PySide6.

Setiap panel: tombol Jalankan, Reset/Re-run, Buka rincian case.

- [ ] **Step 5: Commit**

```powershell
git add src/bpic17/gui
git commit -m "feat(gui): add result panel, case table, timeline, and exercise panels"
```

---

### Task A5.5: Integrasi dan `main.py`

**Files:**
- Modify: `main.py`
- Modify: `src/bpic17/gui/main_window.py`
- Modify: `src/bpic17/gui/panels/*.py`

- [ ] **Step 1: Sambungkan panel ke fungsi asli**

Ganti mock/stub dengan:
- `load_xes` untuk import;
- `build_overview` untuk overview;
- `run_11_7`, `run_11_15`, `run_11_18`, `run_11_22` untuk latihan;
- `get_case_events`, `search_cases`, `case_memberships` untuk explorer;
- `export_summary`, `export_cases` untuk export.

- [ ] **Step 2: Pastikan worker thread**

Semua impor/analisis lewat `AnalysisWorker`; UI thread hanya update tampilan. Progress/status di status bar.

- [ ] **Step 3: Jalankan aplikasi**

```powershell
python main.py
```

Expected: window terbuka; import BPIC17; semua panel bisa dijalankan.

- [ ] **Step 4: Commit**

```powershell
git add main.py src/bpic17/gui
git commit -m "feat(gui): integrate analysis modules and worker threads"
```

---

### Task A5.6: Test referensi, README, requirements, dokumentasi

**Files:**
- Create: `tests/test_bpic17_reference.py`
- Modify: `README.md`
- Modify: `requirements.txt`
- Modify: `docs/perbandingan_hasil.md`
- Modify: `docs/ui_flow.md`
- Modify: `docs/laporan/laporan_tahap1.md`
- Modify: `docs/laporan/kontribusi/anggota5.md`

- [ ] **Step 1: Test referensi**

`test_bpic17_reference.py`:
- skip otomatis jika `data/BPIC17.xes` tidak ada;
- impor log;
- jalankan semua analisis;
- bandingkan A–E dengan toleransi;
- untuk 11.15/11.18, cetak hasil dan bandingkan 13/3 serta 20/8 tanpa gagal keras;
- untuk 11.22, cetak count/percentage.

- [ ] **Step 2: README dan requirements**

README: instalasi, run, test, sumber data, struktur, versi, catatan 5 anggota.
Requirements: pin versi yang sudah diuji.

- [ ] **Step 3: Dokumentasi**

- `docs/perbandingan_hasil.md`: tabel aplikasi vs materi + penjelasan selisih (terutama 11.18: lifecycle, bukan definisi resource).
- `docs/ui_flow.md`: alur dan wireframe.
- `docs/laporan/laporan_tahap1.md`: kerangka sesuai instruksi.
- `docs/laporan/kontribusi/anggota5.md`: kontribusi.

- [ ] **Step 4: Jalankan semua test**

```powershell
pytest -q
```

Expected: lulus; slow test hanya berjalan jika XES tersedia.

- [ ] **Step 5: Commit**

```powershell
git add tests/test_bpic17_reference.py README.md requirements.txt docs
git commit -m "docs(release): add reference test, README, and comparison report"
```

---

### Task A5.7: Log sintetis XES untuk demo

**Files:**
- Create: `scripts/generate_synthetic_xes.py`
- Create: `data/synthetic/edge_*.xes`
- Test: import salah satu file lewat loader

**Interfaces:**
- Consumes: `tests/helpers.make_log`, `pm4py.write_xes` atau `pm4py.write_xes`/DataFrame converter.
- Produces: 8 file XES kecil untuk demo edge case.

- [ ] **Step 1: Buat generator**

Buat `scripts/generate_synthetic_xes.py` yang menghasilkan:
- `edge_accepted_twice.xes`
- `edge_cancel_midtrace.xes`
- `edge_refused_and_accepted.xes`
- `edge_fraud_scheduled_twice.xes`
- `edge_fraud_diff_resource.xes`
- `edge_fraud_same_resource.xes`
- `edge_cancel_then_accepted.xes`
- `edge_accepted_then_cancel.xes`

Gunakan `make_log` untuk DataFrame lalu konversi ke XES dengan PM4Py. Pastikan kolom `_order` tidak wajib ada di XES; loader akan menambahkannya.

- [ ] **Step 2: Jalankan generator**

```powershell
python scripts/generate_synthetic_xes.py
```

Expected: 8 file `.xes` muncul di `data/synthetic/`.

- [ ] **Step 3: Smoke test import**

```powershell
python -c "from bpic17.core.loader import load_xes; df, info = load_xes('data/synthetic/edge_accepted_twice.xes'); print(info.n_cases, info.n_events)"
```

Expected: import berhasil; jumlah case/event sesuai.

- [ ] **Step 4: Commit**

```powershell
git add scripts/generate_synthetic_xes.py data/synthetic
git commit -m "test(data): add synthetic XES logs for edge-case demos"
```

---

## Definition of Done

- `pytest tests/test_ex_11_18.py -v` lulus.
- 11.18 complete-only = 3; 8 Disco dijelaskan karena lifecycle.
- GUI F01–F07 berjalan; import/analisis di worker thread.
- `python main.py` jalan di venv bersih.
- CSV export berfungsi dan bisa dibuka di Excel.
- `docs/perbandingan_hasil.md` dan `docs/ui_flow.md` terisi.
- PR direview dan merge ke `main`.
