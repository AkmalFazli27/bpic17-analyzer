# Dokumentasi Teknis — Process Miner (Tahap 2: Process Discovery & Conformance)

Dokumen ini menjelaskan arsitektur modul, alur data end-to-end, kontrak antarmodul, mekanisme pencegahan hasil basi (*stale results*), penanganan nilai `N/A`, serta petunjuk menjalankan aplikasi dan rangkaian pengujian otomatis.

---

## 1. Arsitektur Modul

Aplikasi dikemas dalam paket `src/bpic17/` dengan pemisahan tegas antara **backend pemrosesan & process mining** (bebas ketergantungan GUI/PySide6) dan **antarmuka desktop PySide6**:

```text
src/bpic17/
├── config.py                     # Konstanta nama kolom kanonik XES & skema evidence
├── models.py                     # Kontrak dataclass bersama Tahap 1 & Tahap 2
├── core/                         # Pemetaan kolom (F08), loader XES, validasi, overview, durasi
│   ├── log_schema.py             # ColumnMapping & ColumnMappingError (Anggota 1)
│   ├── loader.py                 # load_xes, load_mapped_xes, validate_log (Anggota 1)
│   ├── overview.py               # Statistik ringkasan proses
│   └── durations.py              # Perhitungan cycle time level case
├── filters/                      # Pipeline penyaringan berantai (FilterEngine)
├── analysis/                     # Studi kasus Tahap 1 (Exercise 11.7 A–E, 11.15, 11.18, 11.22)
├── explorer/ & export/           # Case Explorer & ekspor CSV Tahap 1
├── mining/                       # Paket Process Discovery & Evaluasi Kualitas (TANPA PySide6)
│   ├── _contract.py              # Pintu impor kontrak dari bpic17.models
│   ├── preprocess.py             # prepare_log(df, mapping) -> PreparedLog (Anggota 2)
│   ├── discovery.py              # run_alpha, run_inductive, format_marking (Anggota 2)
│   ├── render.py                 # check_graphviz, render_petri_svg, legenda simbol (Anggota 3)
│   └── quality.py                # evaluate_quality(prepared, model) -> QualityReport (Anggota 4)
└── gui/                          # Antarmuka desktop PySide6
    ├── main_window.py            # Navigasi sidebar, top bar, filter drawer, status bar (Anggota 5)
    ├── state.py                  # AppState reaktif berbasis Qt Signal & generasi data (Anggota 2)
    ├── workers.py                # AnalysisWorker (QRunnable) & WorkerRunner (QThreadPool)
    ├── dataset_io.py             # Dekompresi sementara .xes.gz & pembungkus impor GUI (Anggota 1)
    ├── style.py                  # Design system & QSS tema terang/gelap
    ├── widgets/
    │   ├── petri_view.py         # PetriView: canvas SVG zoom/pan/fit, marking, ekspor SVG/PNG (Anggota 3)
    │   ├── quality_card.py       # QualityCard: badge soundness, 4 kartu metrik, diagnostik (Anggota 4)
    │   └── ...                   # Komponen UI bersama (PageHeader, StatCard, SectionCard, InfoBanner)
    └── panels/
        ├── dataset_panel.py      # Impor XES, ringkasan log, koreksi pemetaan kolom (Anggota 1)
        ├── discovery_panel.py    # Halaman Process Discovery & Catatan Eksekusi JSON/CSV (Anggota 5)
        └── ...                   # Panel Statistik, Case, Varian, Filter, Exercise Tahap 1, Export, About
```

### Prinsip Pemisahan Tanggung Jawab
1. **Paket `mining/` bebas PySide6**: Seluruh fungsi di `mining/preprocess.py`, `mining/discovery.py`, `mining/render.py`, dan `mining/quality.py` tidak mengimpor modul GUI apa pun sehingga dapat diuji secara independen dan dijalankan di dalam *worker thread*.
2. **Eksekusi Asinkron (`WorkerRunner` & `AnalysisWorker`)**: Impor berkas XES, konversi `EventLog`, eksekusi algoritma discovery, perenderan Graphviz `dot`, serta evaluasi Token-Based Replay dijalankan di luar *main thread* Qt agar antarmuka tidak pernah membeku.
3. **Satu Sumber Kebenaran (`AppState`)**: Perubahan dataset, filter aktif, atau pemetaan kolom menaikkan penghitung `AppState.data_generation` dan memancarkan sinyal Qt untuk membersihkan hasil model lama secara serentak.

---

## 2. Alur Data End-to-End (Impor hingga Ekspor Catatan Eksekusi)

```text
[Berkas .xes / .xes.gz]
        │  dataset_io.import_dataset() -> core.loader.load_mapped_xes()
        ▼
[DataFrame Kanonik + LogInfo + ColumnMapping]
        │  AppState.set_dataset() / AppState.apply_filters()
        │  (menaikkan data_generation, mereset prepared_log & model_results)
        ▼
[DiscoveryPanel: Pengguna memilih Alpha / Inductive + klik "Jalankan Discovery"]
        │
        ├─► Worker Tahap A (_run_discovery_stage):
        │     1. Bila state.prepared_log belum ada untuk generasi aktif:
        │        prepare_log(df, mapping) -> PreparedLog (konversi EventLog SATU KALI + SHA-256 signature)
        │     2. Bila sudah ada, gunakan ulang state.prepared_log yang identik.
        │     3. Jalankan run_alpha(prepared) ATAU run_inductive(prepared, noise_threshold)
        │        (discovery_seconds diukur murni di sekitar panggilan PM4Py dengan time.perf_counter()).
        │
        ├─► Sinkronisasi Thread Utama (GUI):
        │     - Validasi token eksekusi & AppState.data_generation (tolak bila basi/terlambat).
        │     - Simpan PreparedLog & ModelResult ke AppState.
        │     - Kirim ModelResult ke PetriView.set_model() (render SVG asinkron via Graphviz 'dot').
        │     - Aktifkan indikator hitung pada QualityCard.set_busy(True).
        │
        ├─► Worker Tahap B (evaluate_quality):
        │     - Evaluasi independen 5 dimensi PM4Py:
        │       check_soundness, fitness_token_based_replay['log_fitness'],
        │       precision_token_based_replay, generalization_tbr, simplicity_petri_net.
        │     - Kegagalan satu metrik dibungkus menjadi MetricValue(status='na', value=None, reason=...).
        │
        └─► Finalisasi Thread Utama (GUI):
              - Validasi ulang data_generation & data_signature.
              - Tampilkan QualityReport di QualityCard tab terkait (Alpha / Inductive).
              - Rekam ExecutionRecord ke tabel Catatan Eksekusi (siap diekspor ke JSON & CSV).
```

---

## 3. Kontrak Antarmodul

### 3.1 Dataclass Kontrak (`src/bpic17/models.py`)

| Dataclass | Atribut Utama | Keterangan |
|---|---|---|
| `PreparedLog` | `log: EventLog`, `signature: str`, `n_cases: int`, `n_events: int`, `warnings: list[str]` | Hasil konversi tunggal DataFrame aktif menjadi `EventLog` PM4Py dengan urutan `(case:concept:name, time:timestamp, _order)` dan hash SHA-256 `signature`. |
| `ModelResult` | `algorithm: str`, `params: dict`, `net: PetriNet`, `im: Marking`, `fm: Marking`, `n_cases: int`, `n_events: int`, `discovery_seconds: float`, `pm4py_version: str`, `data_signature: str` | Keluaran satu eksekusi algoritma discovery beserta waktu murni discovery dan penanda `data_signature`. |
| `MetricValue` | `value: float \| bool \| None`, `status: str` (`'ok'` / `'na'`), `reason: str \| None`, `seconds: float \| None` | Nilai satu dimensi evaluasi; bila `status == 'na'`, `value` wajib `None` dan `reason` wajib terisi (tidak pernah diganti angka `0`). |
| `QualityReport` | `soundness: MetricValue`, `fitness: MetricValue`, `precision: MetricValue`, `generalization: MetricValue`, `simplicity: MetricValue`, `diagnostics: dict \| None` | Kumpulan hasil soundness dan empat dimensi kualitas untuk satu `ModelResult`. |

### 3.2 Fungsi Kontrak Backend (`src/bpic17/mining/`)

| Modul | Fungsi | Kontrak Perilaku |
|---|---|---|
| `mining/preprocess.py` | `prepare_log(df, mapping=None) -> PreparedLog` | Memvalidasi kolom wajib, menolak timestamp numerik mentah atau nilai kosong, mengurutkan event secara stabil, membangun `EventLog` satu kali, menghash isi kanonik menjadi `signature`, dan mencatat peringatan multi-lifecycle. |
| `mining/discovery.py` | `run_alpha(prepared) -> ModelResult` | Memanggil `pm4py.discover_petri_net_alpha(prepared.log)` dengan parameter default dan mencatat `discovery_seconds` murni. |
| `mining/discovery.py` | `run_inductive(prepared, noise_threshold=0.0) -> ModelResult` | Memvalidasi `0.0 <= noise_threshold <= 1.0`, memanggil `pm4py.discover_petri_net_inductive(prepared.log, noise_threshold=threshold)`, dan mencatat `discovery_seconds` murni. |
| `mining/render.py` | `check_graphviz() -> tuple[bool, str]` | Memeriksa ketersediaan program `dot` di `PATH` tanpa melempar eksepsi; mengembalikan petunjuk instalasi Windows bila tidak ditemukan. |
| `mining/render.py` | `render_petri_svg(net, im, fm) -> bytes` | Membangun sumber DOT melalui visualizer Petri net PM4Py dan merender SVG lewat `dot -Tsvg` tanpa membuka jendela eksternal. |
| `mining/quality.py` | `evaluate_quality(prepared, model) -> QualityReport` | Membaca elemen pertama tuple `pm4py.check_soundness(net, im, fm)` serta `raw['log_fitness']` dari `pm4py.fitness_token_based_replay`, ditambah `precision_token_based_replay`, `generalization_tbr`, dan `simplicity_petri_net` secara independen. |

---

## 4. Jaminan Integritas Hasil di GUI (`DiscoveryPanel` & `AppState`)

1. **Preprocessing Identik untuk Kedua Algoritma**: Saat pengguna menjalankan Alpha Miner lalu Inductive Miner pada log aktif yang sama, `DiscoveryPanel` menggunakan kembali `AppState.prepared_log` sehingga kedua algoritma dan seluruh metrik menerima objek `EventLog` yang sama persis.
2. **Pemisahan Tab Alpha dan Inductive**: Tab **Alpha** dan **Inductive** memiliki instance `PetriView`, `QualityCard`, ringkasan parameter, dan banner error masing-masing. Berpindah tab hanya menyinkronkan header ringkasan halaman tanpa menghapus hasil tab lainnya.
3. **Pembuangan Hasil Basi & Penolakan Worker Terlambat**:
   - Setiap perubahan dataset, filter (`apply_filters` / `reset_filters`), atau pemetaan kolom (`set_column_mapping`) menaikkan `AppState.data_generation` dan mengosongkan `prepared_log` serta `model_results`.
   - Setiap eksekusi worker mengikat `(run_token, data_generation, data_signature)`. Hasil worker yang selesai setelah pengguna mengubah filter atau dataset langsung dibuang dan tidak masuk ke UI maupun `Catatan Eksekusi`.
   - Sebelum menjalankan ulang suatu algoritma pada tab tertentu, tampilan hasil lama pada tab tersebut langsung dibersihkan sehingga bila terjadi kegagalan, pesan error ramah ditampilkan (dengan traceback teknis di balik tombol **Detail**) tanpa menyisakan hasil lama seolah-olah hasil baru.
4. **Aturan `N/A` (Bukan `0`)**: Kegagalan salah satu dimensi metrik atau soundness ditampilkan sebagai `"N/A"` beserta alasan penyebabnya baik di `QualityCard`, tabel `Catatan Eksekusi`, berkas ekspor JSON (`"value": null, "status": "na", "reason": "..."`), maupun berkas ekspor CSV (`"N/A"`).

---

## 5. Cara Menjalankan Aplikasi dan Pengujian

### 5.1 Menjalankan Aplikasi GUI

Pastikan lingkungan virtual Python telah terpasang sesuai `requirements.txt` (dan Graphviz `dot` berada di `PATH` untuk merender diagram Petri net):

```powershell
.\.venv\Scripts\python.exe main.py
```

### 5.2 Menjalankan Rangkaian Tes (`pytest`)

Konfigurasi `pytest` terdapat di `pyproject.toml` (`pythonpath = ["src"]`, `testpaths = ["tests"]`, marker `slow` terdaftar).

```powershell
# 1. Seluruh tes cepat (unit, kontrak, komponen GUI, dan integrasi log sintetis)
.\.venv\Scripts\python.exe -m pytest -q -m "not slow"

# 2. Khusus tes integrasi Process Discovery, MainWindow, dan regresi Tahap 1
.\.venv\Scripts\python.exe -m pytest -v tests/test_discovery_integration.py tests/test_gui_main_window.py tests/test_bpic17_regression.py

# 3. Tes dataset nyata berukuran besar (Sepsis Cases & BPIC17 — otomatis skip bila berkas tidak ada)
.\.venv\Scripts\python.exe -m pytest -v -m slow

# 4. Seluruh rangkaian tes (cepat + slow)
.\.venv\Scripts\python.exe -m pytest -q
```
