# A2 — Process Discovery (F09) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Hasilkan Petri net dari Alpha Miner dan Inductive Miner (`noise_threshold=0.0`) lewat PM4Py pada satu `PreparedLog`, simpan hasil per algoritma di state, dan buang hasil saat data/filter/pemetaan berubah.

**Architecture:** `mining/preprocess.py` mengubah DataFrame aktif menjadi `EventLog` PM4Py satu kali beserta signature data. `mining/discovery.py` memanggil miner PM4Py apa adanya dan membungkus hasil dalam `ModelResult`. `gui/state.py` menyimpan hasil per algoritma, menaikkan `data_generation` setiap data berubah, dan menolak hasil yang selesai terlambat. Semua logika PM4Py hidup di `bpic17.mining` tanpa import PySide6.

**Tech Stack:** Python 3.12, PM4Py 2.7.23.13 (terpasang), pandas 3.1.1, pytest 8.x, PySide6 6.12 (hanya untuk tes state).

**Spec:** `docs/Rencana Proyek Tahap 2 - Process Discovery (Sepsis, PM4Py).pdf`, Bagian 3 (kontrak), Bagian 4 (aturan bersama), Bagian 6 (Anggota 2).

## Global Constraints

- Tidak ada hard-code nama berkas, aktivitas, atau angka hasil; semuanya dari log yang dimuat.
- PM4Py apa adanya: Alpha default, Inductive `noise_threshold=0.0`; tidak ada algoritma atau rumus metrik sendiri.
- `prepare_log` mengonversi log **sekali**; `PreparedLog.log` dipakai kedua miner.
- `discovery_seconds` mengukur hanya panggilan discovery (`time.perf_counter`), tanpa impor, konversi, atau render.
- Setiap hasil membawa `data_signature`; data/filter/pemetaan berubah → hasil dibuang; hasil terlambat diabaikan.
- `warnings` diisi bila `lifecycle:transition` punya lebih dari satu nilai.
- Logika PM4Py tidak boleh mengimpor PySide6; `bpic17.models` tidak boleh mengimpor PM4Py saat runtime.
- Tahap 1 tidak boleh rusak; `pytest` lama tetap lulus.
- Jangan ubah file milik A1, A3, A4, A5 (`config.py`, `core/*`, `gui/panels/*`, `gui/main_window.py`, `gui/widgets/*`, `requirements.txt`, `README.md`).
- Jangan commit dataset, zip, atau screenshot. Jangan push/PR.

## Review Focus

1. Filter menghasilkan DataFrame baru dengan isi berbeda tetapi signature lama → hasil basi harus ditolak.
2. Dua pemanggilan `prepare_log` pada DataFrame yang sama harus menghasilkan signature identik (stabil), dan berbeda saat satu case dihapus.
3. `lifecycle:transition` dengan dua nilai (mis. `start` dan `complete`) harus muncul sebagai warning, bukan crash atau event ganda diam-diam.
4. Timestamp campuran zona waktu / string / NaT harus ditangani: yang valid dikonversi UTC, yang tidak valid ditolak dengan pesan berisi jumlah baris.
5. Pemetaan kolom bentrok (case ID == activity) harus ditolak sebelum konversi, bukan menghasilkan log rusak.
6. Miner gagal (mis. log terlalu kecil untuk Alpha) harus menjadi error informatif, bukan `None` atau hasil lama.

---

### Task 1: Kontrak data (`models.py`)

**Files:**
- Modify: `src/bpic17/models.py`
- Test: `tests/test_mining_contract.py` (create)

**Interfaces:**
- Consumes: tidak ada.
- Produces: `PreparedLog(log, signature, n_cases, n_events, warnings=[])`; `ModelResult(algorithm, params, net, im, fm, n_cases, n_events, discovery_seconds, pm4py_version, data_signature)`; `MetricValue(value, status, reason=None, seconds=None)` dengan `MetricValue.ok(value, seconds=None)` dan `MetricValue.na(reason, seconds=None)`; `QualityReport(soundness, fitness, precision, generalization, simplicity, diagnostics=None)`.

- [ ] **Step 1: Tulis tes kontrak yang gagal**

`tests/test_mining_contract.py`:

```python
from __future__ import annotations

import os
import subprocess
import sys
from dataclasses import fields
from pathlib import Path

import pytest

from bpic17.models import MetricValue, ModelResult, PreparedLog, QualityReport

REPO = Path(__file__).resolve().parents[1]


def test_prepared_log_fields():
    names = [f.name for f in fields(PreparedLog)]
    assert names == ["log", "signature", "n_cases", "n_events", "warnings"]
    prepared = PreparedLog(log=object(), signature="abc", n_cases=2, n_events=5)
    assert prepared.warnings == []


def test_model_result_fields():
    names = [f.name for f in fields(ModelResult)]
    assert names == [
        "algorithm", "params", "net", "im", "fm", "n_cases", "n_events",
        "discovery_seconds", "pm4py_version", "data_signature",
    ]


def test_metric_value_ok_and_na():
    ok = MetricValue.ok(0.75, seconds=0.1)
    assert (ok.value, ok.status, ok.reason) == (0.75, "ok", None)
    na = MetricValue.na("metrik gagal dihitung")
    assert (na.value, na.status, na.reason) == (None, "na", "metrik gagal dihitung")


def test_metric_value_rejects_bad_status():
    with pytest.raises(ValueError):
        MetricValue(value=1.0, status="unknown")


def test_metric_value_na_requires_reason():
    with pytest.raises(ValueError):
        MetricValue(value=None, status="na")


def test_quality_report_fields_and_defaults():
    na = MetricValue.na("tidak tersedia")
    report = QualityReport(
        soundness=MetricValue.ok(True),
        fitness=na, precision=na, generalization=na, simplicity=na,
    )
    assert report.diagnostics is None
    assert [f.name for f in fields(QualityReport)] == [
        "soundness", "fitness", "precision", "generalization", "simplicity",
        "diagnostics",
    ]


def test_models_import_does_not_load_pm4py_or_pyside():
    env = dict(os.environ)
    env["PYTHONPATH"] = str(REPO / "src")
    code = (
        "import sys, bpic17.models; "
        "assert 'pm4py' not in sys.modules, 'pm4py imported'; "
        "assert 'PySide6' not in sys.modules, 'PySide6 imported'"
    )
    result = subprocess.run(
        [sys.executable, "-c", code], cwd=REPO, env=env,
        capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stderr
```

- [ ] **Step 2: Jalankan tes, pastikan gagal**

Run: `.venv\Scripts\python.exe -m pytest tests/test_mining_contract.py -q`
Expected: FAIL — `ImportError: cannot import name 'PreparedLog'`.

- [ ] **Step 3: Implementasikan dataclass**

Tambahkan `from __future__ import annotations` di baris pertama `src/bpic17/models.py`, lalu append:

```python
if TYPE_CHECKING:
    from pm4py.objects.log.obj import EventLog
    from pm4py.objects.petri_net.obj import Marking, PetriNet


@dataclass
class PreparedLog:
    log: EventLog
    signature: str
    n_cases: int
    n_events: int
    warnings: list[str] = field(default_factory=list)


@dataclass
class ModelResult:
    algorithm: str
    params: dict
    net: PetriNet
    im: Marking
    fm: Marking
    n_cases: int
    n_events: int
    discovery_seconds: float
    pm4py_version: str
    data_signature: str


@dataclass
class MetricValue:
    value: float | bool | None
    status: str
    reason: str | None = None
    seconds: float | None = None

    def __post_init__(self) -> None:
        if self.status not in {"ok", "na"}:
            raise ValueError("status MetricValue harus 'ok' atau 'na'.")
        if self.status == "na" and not self.reason:
            raise ValueError("MetricValue berstatus 'na' wajib punya reason.")

    @classmethod
    def ok(cls, value, seconds=None) -> MetricValue: ...
    @classmethod
    def na(cls, reason: str, seconds=None) -> MetricValue: ...


@dataclass
class QualityReport:
    soundness: MetricValue
    fitness: MetricValue
    precision: MetricValue
    generalization: MetricValue
    simplicity: MetricValue
    diagnostics: dict | None = None
```

- [ ] **Step 4: Jalankan tes, pastikan lulus**

Run: `.venv\Scripts\python.exe -m pytest tests/test_mining_contract.py -q`
Expected: PASS.

- [ ] **Step 5: Commit**

```powershell
git add src/bpic17/models.py tests/test_mining_contract.py docs/superpowers/plans/2026-12-05-a2-f09-process-discovery.md
git commit -m "feat(models): add A2 process discovery contracts"
```

---

### Task 2: Preprocessing (`mining/preprocess.py`)

**Files:**
- Create: `src/bpic17/mining/__init__.py`
- Create: `src/bpic17/mining/preprocess.py`
- Test: `tests/test_mining_preprocess.py` (create)

**Interfaces:**
- Consumes: `config.CASE_ID`, `ACTIVITY`, `TIMESTAMP`, `LIFECYCLE`, `ORDER`; `PreparedLog`.
- Produces: `prepare_log(df, mapping=None) -> PreparedLog`; `normalize_mapping(mapping) -> dict[str, str]` dengan kunci `case_id`, `activity`, `timestamp`; `DEFAULT_MAPPING`.

- [ ] **Step 1: Tulis tes preprocessing yang gagal**

`tests/test_mining_preprocess.py` memakai `tests.helpers.make_log` dan `types.SimpleNamespace`. Tes wajib:

```python
from bpic17.mining.preprocess import DEFAULT_MAPPING, normalize_mapping, prepare_log

def test_prepare_default_mapping(basic_log): ...
    # n_cases == 2, n_events == 3, len(prepared.log) == 2,
    # trace pertama ["A", "B"], warning == []
def test_prepare_custom_mapping_dict(): ...
    # DataFrame kolom "case_id"/"activity"/"timestamp" + mapping dict
def test_prepare_accepts_object_mapping(): ...
    # SimpleNamespace(case_id="case_id", activity="activity", timestamp="timestamp")
def test_prepare_missing_column_raises(): ...
def test_prepare_duplicate_roles_raises(): ...
def test_prepare_invalid_timestamp_raises(): ...
def test_prepare_null_case_or_activity_raises(): ...
def test_prepare_empty_log_raises(empty_log): ...
def test_prepare_warns_on_multiple_lifecycles(): ...
def test_prepare_no_warning_single_lifecycle(basic_log): ...
def test_prepare_signature_is_stable(basic_log): ...
def test_prepare_signature_changes_when_rows_change(basic_log): ...
def test_prepare_does_not_mutate_input(basic_log): ...
def test_prepare_uses_timestamp_then_order(basic_log): ...
    # event dengan timestamp sama mengikuti _order
def test_prepare_converts_once(basic_log, monkeypatch): ...
    # hitung panggilan preprocess.pm4py.convert_to_event_log == 1
def test_normalize_mapping_defaults_and_errors(): ...
```

- [ ] **Step 2: Jalankan tes, pastikan gagal**

Run: `.venv\Scripts\python.exe -m pytest tests/test_mining_preprocess.py -q`
Expected: FAIL — `ModuleNotFoundError: No module named 'bpic17.mining'`.

- [ ] **Step 3: Implementasikan `normalize_mapping` + `prepare_log`**

Ketentuan:
- `DEFAULT_MAPPING = {"case_id": config.CASE_ID, "activity": config.ACTIVITY, "timestamp": config.TIMESTAMP}`.
- `mapping` boleh `None`, `Mapping` dengan subset tiga kunci itu, atau objek ber-atribut sama; kunci/atribut `None` jatuh ke default; kunci asing atau tipe bukan `str` → `ValueError`; dua peran memakai kolom sama → `ValueError`.
- Validasi DataFrame: `TypeError` bila bukan DataFrame; `ValueError("Log kosong...")` bila `df.empty`; kolom hilang → `ValueError` menyebut peran dan nama kolom.
- Salin `df.copy()`, pastikan `ORDER` ada (isi `range(len)`), konversi timestamp `pd.to_datetime(..., errors="coerce", utc=True, format="mixed")`; hitung NaT → `ValueError` dengan jumlah; case ID/activity null → `ValueError` dengan jumlah.
- Urutkan `[CASE_ID, TIMESTAMP, ORDER]` stable, `reset_index(drop=True)`.
- Bangun `working` = kolom tiga peran di-rename ke nama kanonik, konversi via `pm4py.convert_to_event_log(working, case_id_key=CASE_ID)` **satu kali**.
- `warnings`: bila `LIFECYCLE` ada dan `nunique(dropna=True) > 1`, satu pesan berisi nilai terurut.
- `signature = sha256(mapping JSON + n_cases:n_events + hash_pandas_object(tiga kolom kanonik))`.
- Kembalikan `PreparedLog(log=event_log, signature=..., n_cases=..., n_events=len(working), warnings=warnings)`.

- [ ] **Step 4: Jalankan tes, pastikan lulus**

Run: `.venv\Scripts\python.exe -m pytest tests/test_mining_preprocess.py tests/test_contract.py -q`
Expected: PASS.

- [ ] **Step 5: Commit**

```powershell
git add src/bpic17/mining/__init__.py src/bpic17/mining/preprocess.py tests/test_mining_preprocess.py
git commit -m "feat(mining): prepare PM4Py event log once with data signature"
```

---

### Task 3: Discovery (`mining/discovery.py`)

**Files:**
- Create: `src/bpic17/mining/discovery.py`
- Test: `tests/test_mining_discovery.py` (create)

**Interfaces:**
- Consumes: `PreparedLog`, `ModelResult`; `pm4py.discover_petri_net_alpha`, `pm4py.discover_petri_net_inductive`.
- Produces: `run_alpha(prepared) -> ModelResult`; `run_inductive(prepared, noise_threshold=0.0) -> ModelResult`; `DiscoveryError(RuntimeError)`; `model_structure_counts(model) -> dict[str, int]` (`places`, `transitions`, `arcs`); `format_marking(marking) -> str`.

- [ ] **Step 1: Tulis tes discovery yang gagal**

Tes wajib:

```python
def test_run_alpha_returns_model(prepared_basic): ...
    # algorithm=="alpha", params=={}, n_cases/n_events/data_signature cocok,
    # pm4py_version == pm4py.__version__, net/im/fm tidak kosong
def test_run_inductive_default_noise_threshold(prepared_basic): ...
    # params == {"noise_threshold": 0.0}
def test_run_inductive_custom_noise_threshold(prepared_basic): ...
def test_run_inductive_rejects_out_of_range(prepared_basic): ...
def test_discovery_seconds_measures_call_only(prepared_basic, monkeypatch): ...
    # monkeypatch discovery.pm4py.discover_petri_net_alpha dengan sleep 0.05,
    # assert 0.04 <= result.discovery_seconds < 0.5
def test_run_alpha_wraps_errors(prepared_basic, monkeypatch): ...
    # monkeypatch agar raise RuntimeError("boom") -> DiscoveryError memuat "alpha" dan "boom"
def test_run_alpha_rejects_non_prepared(): ...
def test_model_structure_counts(prepared_basic): ...
def test_format_marking_sorted_and_empty(): ...
```

- [ ] **Step 2: Jalankan tes, pastikan gagal**

Run: `.venv\Scripts\python.exe -m pytest tests/test_mining_discovery.py -q`
Expected: FAIL — `ModuleNotFoundError: No module named 'bpic17.mining.discovery'`.

- [ ] **Step 3: Implementasikan modul**

Ketentuan:
- `run_alpha`: `start = time.perf_counter()` lalu `pm4py.discover_petri_net_alpha(prepared.log)` lalu `elapsed`; `params={}`; `algorithm="alpha"`.
- `run_inductive(prepared, noise_threshold=0.0)`: validasi `0.0 <= noise_threshold <= 1.0`; panggil `pm4py.discover_petri_net_inductive(prepared.log, noise_threshold=noise_threshold)`; `params={"noise_threshold": noise_threshold}`.
- Keduanya: `pm4py_version=pm4py.__version__`, `n_cases/n_events/data_signature` dari `prepared`; bungkus exception jadi `DiscoveryError(f"Discovery {algorithm} gagal: {exc}")`.
- `format_marking`: urutkan nama place, `"nama=jumlah"` dipisah `", "`, marking kosong → `"kosong"`.

- [ ] **Step 4: Jalankan tes, pastikan lulus**

Run: `.venv\Scripts\python.exe -m pytest tests/test_mining_discovery.py tests/test_mining_preprocess.py -q`
Expected: PASS.

- [ ] **Step 5: Commit**

```powershell
git add src/bpic17/mining/discovery.py tests/test_mining_discovery.py
git commit -m "feat(mining): run alpha and inductive miners with honest timing"
```

---

### Task 4: State model discovery (`gui/state.py`)

**Files:**
- Modify: `src/bpic17/gui/state.py`
- Test: `tests/test_gui_state_mining.py` (create)

**Interfaces:**
- Consumes: `PreparedLog`, `ModelResult`, `AppState` yang ada.
- Produces: `AppState.data_generation: int`; `AppState.column_mapping`; `AppState.prepared_log`; `AppState.model_results: dict[str, ModelResult]`; `AppState.model_result_for(algorithm)`; `AppState.set_column_mapping(mapping)`; `AppState.set_prepared_log(prepared, *, generation=None) -> bool`; `AppState.set_model_result(result, *, generation=None) -> bool`; `AppState.clear_models()`; signal `prepared_changed = Signal()`, `models_changed = Signal(str)`.

- [ ] **Step 1: Tulis tes state yang gagal**

Tes wajib:

```python
def test_initial_mining_state(qt_app): ...
    # data_generation == 0, prepared_log None, model_results == {}, column_mapping None
def test_set_prepared_log_accepts_current_generation(qt_app, prepared): ...
def test_set_prepared_log_rejects_stale_generation(qt_app, prepared): ...
def test_set_model_result_accepts_matching_signature(qt_app, prepared, model): ...
def test_set_model_result_rejects_stale_generation(...): ...
def test_set_model_result_rejects_signature_mismatch(...): ...
def test_filter_change_clears_models_and_bumps_generation(...): ...
def test_reset_filters_invalidates_models(...): ...
def test_new_dataset_invalidates_models(...): ...
def test_set_column_mapping_invalidates_models(...): ...
def test_clear_models_keeps_prepared(...): ...
def test_models_changed_signal_payload(...): ...
```

- [ ] **Step 2: Jalankan tes, pastikan gagal**

Run: `.venv\Scripts\python.exe -m pytest tests/test_gui_state_mining.py -q`
Expected: FAIL — `AttributeError: 'AppState' object has no attribute 'data_generation'`.

- [ ] **Step 3: Implementasikan state**

Ketentuan:
- `__init__`: `_data_generation = 0`, `_column_mapping = None`, `_prepared_log = None`, `_model_results = {}`.
- `_invalidate_models()`: set prepared/model None/kosong, `_data_generation += 1`, emit `models_changed.emit("")`.
- Panggil `_invalidate_models()` di `set_dataset`, `clear_dataset`, `apply_filters`, `reset_filters`, `set_column_mapping` (setelah kolom mapping disimpan), **bukan** di `set_dataset_status`.
- `set_prepared_log`: tolak bila `generation` tidak sama dengan `_data_generation` (return False); simpan; emit `prepared_changed`; return True.
- `set_model_result`: tolak bila generation basi, prepared None, atau `result.data_signature != prepared.signature`; simpan per `result.algorithm`; emit `models_changed.emit(result.algorithm)`; return True.
- `clear_models`: kosongkan prepared + hasil, emit; tidak menaikkan generation.

- [ ] **Step 4: Jalankan tes, pastikan lulus**

Run: `.venv\Scripts\python.exe -m pytest tests/test_gui_state_mining.py tests/test_gui_state.py -q`
Expected: PASS.

- [ ] **Step 5: Commit**

```powershell
git add src/bpic17/gui/state.py tests/test_gui_state_mining.py
git commit -m "feat(state): store discovery results and reject stale runs"
```

---

### Task 5: Validasi Sepsis + skrip

**Files:**
- Create: `tests/test_mining_sepsis_slow.py`
- Create: `scripts/validate_a2_discovery.py`
- Test: keduanya dijalankan langsung.

**Interfaces:**
- Consumes: `bpic17.gui.dataset_io.load_dataset_file`, seluruh modul A2.
- Produces: bukti angka Sepsis dan skrip reproduksi.

- [ ] **Step 1: Tulis tes slow**

Tes menandai `pytestmark = pytest.mark.slow`; mencari dataset di `datasets/Sepsis Cases - Event Log.xes.gz`, `data/Sepsis Cases - Event Log.xes.gz`, `data/Sepsis.xes.gz`; skip bila tidak ada. Alur: `load_dataset_file(path)` → `prepare_log(df)` → `run_alpha` + `run_inductive`. Assert `n_cases == 1050`, `n_events == 15214`, `len(prepared.log) == 1050`, kedua model punya place/transition/arc > 0, `data_signature` sama, dan `discovery_seconds > 0`.

- [ ] **Step 2: Jalankan tes, pastikan lulus**

Run: `.venv\Scripts\python.exe -m pytest tests/test_mining_sepsis_slow.py -q`
Expected: PASS (dataset ada di mesin ini).

- [ ] **Step 3: Tulis skrip validasi**

`scripts/validate_a2_discovery.py` menerima path opsional (default kandidat Sepsis), menjalankan alur yang sama, mencetak: path, case/event, signature pendek, jumlah place/transition/arc, marking, parameter, versi PM4Py, waktu discovery. Lalu memfilter satu activity memakai `FilterEngine`/`AttributeFilter` dan membuktikan signature berubah serta model lama tidak cocok. Exit code 1 bila dataset tidak ada.

- [ ] **Step 4: Jalankan skrip dan rekam angka**

Run: `.venv\Scripts\python.exe scripts/validate_a2_discovery.py`
Expected: Alpha dan Inductive menghasilkan model; signature filter berbeda; exit 0.

- [ ] **Step 5: Commit**

```powershell
git add tests/test_mining_sepsis_slow.py scripts/validate_a2_discovery.py
git commit -m "test(mining): validate discovery on full Sepsis log"
```

---

### Task 6: Dokumentasi hasil

**Files:**
- Create: `docs/laporan/analisis_a2_f09_discovery.md`
- Modify: `docs/laporan/kontribusi/anggota2.md`

- [ ] **Step 1: Tulis laporan analisis**

Isi: dataset dan versi, pemetaan kolom, jumlah case/event, parameter, tabel Alpha/Inductive (place/transition/arc, initial/final marking, waktu discovery dari output skrip), bukti signature berubah saat filter, cara reproduksi, dan batasan (soundness/metrik milik A4; render milik A3; halaman GUI milik A5).

- [ ] **Step 2: Tambah bagian Tahap 2 di laporan kontribusi**

Bagian baru: file yang dikerjakan, tes, angka Sepsis nyata, keputusan (mapping duck-typed, signature isi data, generation), dan risiko.

- [ ] **Step 3: Verifikasi penuh**

Run: `.venv\Scripts\python.exe -m pytest -q`
Expected: seluruh tes lulus; tes lama tidak berubah perilakunya.

- [ ] **Step 4: Commit**

```powershell
git add docs/laporan/analisis_a2_f09_discovery.md docs/laporan/kontribusi/anggota2.md
git commit -m "docs(a2): record F09 discovery results on Sepsis"
```

---

## Definition of Done

- `prepare_log` mengonversi sekali, menghasilkan signature stabil, dan memberi warning lifecycle.
- `run_alpha` dan `run_inductive(noise_threshold=0.0)` menghasilkan `ModelResult` lengkap dari Sepsis.
- State menyimpan hasil per algoritma, membuang saat data/filter/mapping berubah, dan menolak hasil basi.
- Seluruh `pytest` lulus; tidak ada file milik anggota lain yang berubah.
