# Proyek Tahap 1: Aplikasi Desktop Analisis Event Log BPIC17

**Pembagian tugas rinci (5 anggota) dan struktur project**
Basis: *Instruksi Proyek Tahap 1* (versi 16 November 2026) dan *BPIC-2017.pdf*

---

## 1. Ringkasan Pembagian

| # | Anggota | Peran | Modul Utama | Bobot Rubrik |
|---|---|---|---|---|
| 1 | Anggota 1 | **Data & Core Engine** + 11.22 | `loader`, `overview`, `ex_11_22` | **20%** |
| 2 | Anggota 2 | **Analis 11.7 (A, B, C)** | `ex_11_7` (bagian A–C), `filters.contains` | **20%** |
| 3 | Anggota 3 | **Analis 11.7 (D, E)** + Explorer/Export | `ex_11_7` (bagian D–E), `explorer`, `exporter` | **22%** |
| 4 | Anggota 4 | **Analis 11.15** + dokumentasi lifecycle | `ex_11_15` | **20%** |
| 5 | Anggota 5 | **Analis 11.18** + **GUI Lead & Integrator** | `ex_11_18`, `gui/*`, `workers` | **18%** |

> Bobot Anggota 5 sengaja lebih kecil karena beban GUI, threading, dan integrasi tidak punya baris sendiri di rubrik tetapi beratnya nyata.

### Rincian Bobot per Komponen Rubrik

| Komponen Rubrik | Bobot | Penanggung Jawab |
|---|---|---|
| Import & overview | 10% | Anggota 1 |
| Exercise 11.7 (A, B, C) | 18% (3 × 6%) | Anggota 2 |
| Exercise 11.7 (D, E) | 12% (2 × 6%) | Anggota 3 |
| Exercise 11.15 | 15% | Anggota 4 |
| Exercise 11.18 | 15% | Anggota 5 |
| Exercise 11.22 | 10% | Anggota 1 |
| Case Explorer & ekspor | 10% | Anggota 3 |
| Pengujian & dokumentasi | 10% | Dibagi: A2 = 2%, A4 = 5% (11.15 dan 11.22), A5 = 3% (11.18 dan laporan) |

Pembagian 6% per subsoal 11.7 adalah kesepakatan internal, karena rubrik hanya memberi total 30%. Boleh disesuaikan.

---

## 1A. Alur Kerja yang Diminta Dosen (Info Tambahan)

Urutan pengerjaan tugas ini **bukan langsung coding GUI**. Ada tiga tahap:

| Tahap | Apa yang dilakukan | Alat | Luaran |
|---|---|---|---|
| **1. Disco** | Kerjakan slide latihan BPIC (11.7, 11.15, 11.18, 11.22) secara manual sampai tahu **cara mendapatkan jawabannya** | Disco (yang sudah dipelajari di awal) | Jawaban acuan + catatan langkah + screenshot per latihan |
| **2. PM4Py** | Terjemahkan langkah Disco menjadi kode: filter, hitung case, cycle time | PM4Py di Jupyter Notebook (`.ipynb`) atau console | Notebook prototipe yang hasilnya cocok dengan Disco |
| **3. GUI** | Pindahkan logika yang sudah terbukti ke modul `.py`, lalu bangun GUI dan fitur F01 sampai F07 | PM4Py + GUI desktop | Aplikasi final |

> Notebook/console hanya boleh dipakai sebagai **tempat bereksperimen**. Yang dikumpulkan dan didemokan tetap **aplikasi GUI** yang bisa jalan tanpa membuka notebook atau mengedit kode.

### Tugas Tahap Disco per Anggota

Setiap anggota mengerjakan di Disco **latihan yang sama dengan modul yang akan ia kodekan**. Dengan begitu, orang yang menulis kodenya sudah paham logika filternya.

| Anggota | Latihan di Disco | Cara di Disco (nama menu bisa sedikit beda antarversi) | Dicatat |
|---|---|---|---|
| **A1** | 11.22 + Overview | Statistics (jumlah case, event, mean case duration). 11.22: *follower filter* `O_Cancelled` eventually followed by `O_Accepted` | Jumlah case, persentase terhadap total |
| **A2** | 11.7 A, B, C | A, B dari ringkasan Statistics. C: filter case yang memuat `O_Accepted`, lalu lihat jumlah case dan mean case duration | Jumlah dan mean duration tiap butir |
| **A3** | 11.7 D, E | D: filter case yang memuat `O_Refused`. E: *endpoints filter* dengan end activity `O_Cancelled` | Jumlah dan mean duration D dan E |
| **A4** | 11.15 | *Follower filter*: `W_Assess Potential Fraud` eventually followed by `W_Assess Potential Fraud` | Jumlah case; **coba juga variasi lifecycle** (complete saja vs semua status) |
| **A5** | 11.18 | *Follower filter* seperti 11.15 + kondisi **resource sama** | Jumlah case; bandingkan dengan hasil A4 |

### Yang Wajib Didokumentasikan dari Tahap Disco

Satu file per orang di `docs/disco/` (mis. `disco_a2_ex117_abc.md`) berisi:
1. Langkah filter yang dipakai (urutan klik/pengaturan)
2. Screenshot Disco sebelum dan sesudah filter
3. Angka hasil (jumlah case, mean cycle time)
4. Daftar 3 sampai 5 case ID contoh yang lolos (nanti dipakai untuk memverifikasi kode PM4Py)

File ini jadi **kunci jawaban** untuk menguji kode di tahap 2 dan 3.

### Catatan Penting: Hasil Disco Bisa Beda dari Definisi Soal

Materi sendiri menunjukkan bahwa Disco menghitung 11.15 sebagai **20 case** (karena ikut menghitung event yang hanya scheduled/start atau aborted), sedangkan hitungan *complete-only* (Celonis) adalah **13 case**. Hal serupa berlaku untuk 11.18 (Disco 8 case).

Karena instruksi meminta hanya occurrence berstatus **complete**, maka:
- Aplikasi harus menjawab dengan aturan **complete-only** sebagai jawaban utama
- A4 dan A5 sebaiknya menjalankan **dua varian** di notebook: (a) semua status seperti Disco, (b) complete-only, supaya selisihnya bisa dijelaskan di laporan
- Opsional di GUI: tombol/checkbox "Hitung semua lifecycle (cara Disco)" yang ditandai sebagai pembanding, bukan jawaban resmi

### Alur Per Latihan (dari Disco ke GUI)

```
Disco (cari cara + angka acuan)
   → Notebook PM4Py (terjemahkan ke kode, cocokkan dengan angka Disco)
      → Modul .py di src/bpic17/analysis/ (fungsi murni + unit test)
         → Panel GUI (tombol jalankan, hasil, bukti case, ekspor)
```

---

## 1B. Dependency Antaranggota dan Cara Kerja Paralel

Pada dasarnya semua anggota bisa jalan **paralel dari hari pertama**. Tahap Disco dan notebook tidak butuh kode siapa pun. Dependency baru muncul saat kode dipindah ke modul `.py`, dan semuanya bisa diatasi dengan fondasi bersama + stub.

### Tabel Dependency

| Yang butuh | Butuh dari | Menghambat? | Solusi |
|---|---|---|---|
| Semua anggota | `loader`, `case_durations()` (A1) | Ringan | Di notebook cukup `pm4py.read_xes` + `convert_to_dataframe` langsung. Di tahap modul, A1 push `models.py`, `loader`, `durations` lebih dulu (target 1 sampai 2 hari, sekitar 50 baris) |
| A3 (11.7 D) | `filter_contains` (A2) | Ringan | Stub satu baris pandas, diganti ke import `filters_contains` setelah A2 merge |
| A5 (11.18) | `get_complete_occurrences` (A4) | Ringan | Fungsi kecil, A4 kerjakan **pertama** di hari 0 sampai 1 dan push ke `core/filters.py`; A5 pakai stub sementara |
| A2 (penggabung `ex_11_7.py`) | `run_de` (A3) | Ringan | Penggabung hanya `run_abc(df) + run_de(df)`; dikerjakan terakhir setelah kedua bagian merge |
| A5 (GUI) | Semua modul analisis | Tidak | Bangun GUI dari `AnalysisResult` **mock**, sambungkan ke fungsi asli belakangan |
| A3 (explorer, ekspor) | Hasil modul lain | Tidak | Cukup butuh dataclass `AnalysisResult` |
| A4 (review tes 11.22) | Tes A1 | Tidak | Hanya urutan review di akhir |

### Hari 0 sampai 1: Fondasi Bersama (jangan dilewati)

Dikerjakan cepat (30 sampai 60 menit per item) sebelum yang lain mulai menulis modul:

| PJ | Item | Isi |
|---|---|---|
| A1 | `models.py`, `config.py`, stub `loader.py` dan `durations.py` | Dataclass `AnalysisResult`, konstanta nama kolom/aktivitas, `load_xes` dan `case_durations` versi awal |
| A4 | `get_complete_occurrences` di `core/filters.py` | Filter aktivitas + lifecycle complete (versi awal) |
| A5 | `tests/helpers.py`, `conftest.py`, setup repo | Builder log sintetis, fixture, struktur folder kosong di Git |

Setelah ketiganya merge ke `main`, A2, A3, dan A5 tinggal `git pull` dan lanjut.

### Aturan Supaya Tidak Konflik Merge

1. **Satu file, satu pemilik.** File yang tadinya dipegang dua orang sudah dipecah (lihat struktur folder dan Bagian 5).
2. **Stub memakai signature kontrak yang sama persis**, jadi saat diganti ke versi asli tidak ada baris lain yang berubah.
3. **Urutan merge saran:** fondasi hari 0 (A1, A4, A5), lalu modul analisis (A2, A3, A4, A1, A5 bebas urutan), lalu penggabung `ex_11_7.py` (A2), lalu integrasi GUI (A5).
4. Setiap PR kecil dan fokus pada satu file.

---

## 2. Struktur Project

```
bpic17-analyzer/
├── README.md                    # Instalasi, cara pakai, struktur folder (A5)
├── requirements.txt             # Dependency + versi (A5)
├── pyproject.toml               # Opsional: konfigurasi package/tooling
├── .gitignore                   # Abaikan data/*.xes, __pycache__, venv, dll.
│
├── main.py                      # Entry point aplikasi (A5)
│
├── data/
│   ├── README.md                # Sumber & versi dataset BPIC17 (A1)
│   ├── .gitkeep                 # File .xes TIDAK di-commit (ukuran besar)
│   └── synthetic/               # Log sintetis untuk uji (XES kecil)
│       ├── edge_accepted_twice.xes
│       ├── edge_cancel_midtrace.xes
│       ├── edge_refused_and_accepted.xes
│       ├── edge_fraud_scheduled_twice.xes
│       ├── edge_fraud_diff_resource.xes
│       ├── edge_fraud_same_resource.xes
│       ├── edge_cancel_then_accepted.xes
│       └── edge_accepted_then_cancel.xes
│
├── src/
│   └── bpic17/
│       ├── __init__.py
│       ├── config.py            # Konstanta: nama aktivitas, kolom, tipe lifecycle (A1)
│       ├── models.py            # Dataclass AnalysisResult, LogInfo, dll. (A1 + A5)
│       │
│       ├── core/
│       │   ├── __init__.py
│       │   ├── loader.py        # Import XES, validasi atribut (A1)
│       │   ├── overview.py      # Statistik dasar & frekuensi aktivitas (A1)
│       │   ├── durations.py     # case_duration() & helper waktu (A1)
│       │   ├── filters.py       # get_complete_occurrences (A4) + re-export filter_* (A4)
│       │   ├── filters_contains.py  # filter_contains (A2)
│       │   └── filters_endpoint.py  # filter_endpoint (A3)
│       │
│       ├── analysis/
│       │   ├── __init__.py
│       │   ├── ex_11_7.py       # Penggabung: run_11_7 = run_abc + run_de (A2)
│       │   ├── ex_11_7_abc.py   # 11.7 A, B, C (A2)
│       │   ├── ex_11_7_de.py    # 11.7 D, E (A3)
│       │   ├── ex_11_15.py      # Repeated complete (A4)
│       │   ├── ex_11_18.py      # Same resource (A5)
│       │   └── ex_11_22.py      # Eventually follows (A1)
│       │
│       ├── explorer/
│       │   ├── __init__.py
│       │   └── case_detail.py   # Rincian event per case (A3)
│       │
│       ├── export/
│       │   ├── __init__.py
│       │   └── exporter.py      # Ekspor CSV ringkasan + daftar case (A3)
│       │
│       ├── gui/
│       │   ├── __init__.py
│       │   ├── main_window.py   # Jendela utama, navigasi (A5)
│       │   ├── workers.py       # Background thread + progress (A5)
│       │   ├── widgets/
│       │   │   ├── case_table.py     # Tabel case + pencarian ID (A5, logika dari A3)
│       │   │   ├── result_panel.py   # Komponen tampil hasil seragam (A5)
│       │   │   └── timeline_view.py  # Timeline/trace event (A5)
│       │   └── panels/
│       │       ├── dataset_panel.py  # Import & status (A5 + A1)
│       │       ├── overview_panel.py # (A5 + A1)
│       │       ├── ex_11_7_panel.py  # (A5 + A2/A3)
│       │       ├── ex_11_15_panel.py # (A5 + A4)
│       │       ├── ex_11_18_panel.py # (A5)
│       │       ├── ex_11_22_panel.py # (A5 + A1)
│       │       ├── explorer_panel.py # (A5 + A3)
│       │       ├── export_panel.py   # (A5 + A3)
│       │       └── about_panel.py    # Versi Python, PM4Py, dependency (A1)
│       │
│       └── utils/
│           ├── __init__.py
│           └── logging_setup.py
│
├── notebooks/                   # Prototipe PM4Py (eksperimen saja, bukan deliverable utama)
│   ├── a1_overview_ex1122.ipynb
│   ├── a2_ex117_abc.ipynb
│   ├── a3_ex117_de.ipynb
│   ├── a4_ex1115_lifecycle.ipynb
│   └── a5_ex1118.ipynb
│
├── tests/
│   ├── conftest.py              # Fixture log sintetis (A5 koordinasi)
│   ├── helpers.py               # Builder log sintetis kecil (A5)
│   ├── test_loader.py           # (A1)
│   ├── test_overview.py         # (A1)
│   ├── test_durations.py        # (A1)
│   ├── test_ex_11_7_abc.py      # (A2)
│   ├── test_ex_11_7_de.py       # (A3)
│   ├── test_ex_11_15.py         # (A4)
│   ├── test_ex_11_18.py         # (A5)
│   ├── test_ex_11_22.py         # (A1 + A4 review)
│   ├── test_exporter.py         # (A3)
│   └── test_bpic17_reference.py # Bandingkan hasil dengan materi (A5)
│
├── docs/
│   ├── laporan/
│   │   ├── laporan_tahap1.md    # Laporan utama (A5 koordinator, semua kontribusi)
│   │   └── kontribusi/          # Satu file per anggota
│   │       ├── anggota1.md
│   │       ├── anggota2.md
│   │       ├── anggota3.md
│   │       ├── anggota4.md
│   │       └── anggota5.md
│   ├── disco/                   # Hasil kerja manual di Disco (kunci jawaban)
│   │   ├── disco_a1_overview_ex1122.md
│   │   ├── disco_a2_ex117_abc.md
│   │   ├── disco_a3_ex117_de.md
│   │   ├── disco_a4_ex1115.md
│   │   ├── disco_a5_ex1118.md
│   │   └── screenshots/
│   ├── requirements_matrix.md   # Matriks kebutuhan soal → fungsi (Tahap 1, semua)
│   ├── definisi_filter.md       # Definisi operasional setiap filter (A1 + semua)
│   ├── lifecycle_bpic17.md      # Cara identifikasi lifecycle complete (A4)
│   ├── ui_flow.md               # Alur UI + sketsa wireframe (A5)
│   ├── perbandingan_hasil.md    # Hasil app vs materi + penjelasan selisih (A5)
│   └── screenshots/             # Screenshot menu + jejak 11.15, 11.18, 11.22
│
└── exports/                     # Output CSV hasil ekspor (di-.gitignore)
```

---

## 3. Kontrak Antarmodul (Wajib Disepakati di Hari Pertama)

Ini bagian paling penting supaya modul dari 5 orang bisa digabung tanpa konflik.

### 3.1 Format data log (DataFrame standar)

Semua fungsi analisis menerima **satu DataFrame** hasil `pm4py.convert_to_dataframe`, dengan kolom:

| Kolom | Arti | Wajib? |
|---|---|---|
| `case:concept:name` | Case ID | Ya |
| `concept:name` | Nama aktivitas | Ya |
| `time:timestamp` | Timestamp event | Ya |
| `lifecycle:transition` | start / complete / schedule / dll. | Opsional (dideteksi) |
| `org:resource` | Resource pelaku | Opsional (dideteksi) |
| `_order` | Indeks urutan asli event di file (ditambah loader) | Ya (dibuat loader) |

**Aturan urutan event:** urutkan dengan `(case:concept:name, time:timestamp, _order)`. Kolom `_order` menjamin urutan stabil saat timestamp sama. Aturan ini didokumentasikan A1 dan dipakai semua modul.

### 3.2 Format hasil analisis (dataclass seragam)

```python
# src/bpic17/models.py
from dataclasses import dataclass, field
import pandas as pd

@dataclass
class AnalysisResult:
    code: str                      # contoh: "11.7-C"
    title: str                     # contoh: "Successful cases"
    rule: str                      # deskripsi aturan filter dalam bahasa manusia
    n_cases: int                   # jumlah case lolos filter
    denominator: int               # total case pada log aktif
    percentage: float | None       # n_cases / denominator * 100 (jika relevan)
    mean_cycle_days: float | None  # rata-rata cycle time kelompok (hari)
    case_ids: list[str]            # daftar case ID terpilih
    evidence: pd.DataFrame | None  # event bukti (case, aktivitas, ts, lifecycle, resource)
    notes: list[str] = field(default_factory=list)  # catatan (resource kosong, dll.)
```

### 3.3 Signature fungsi yang disepakati

```python
# core/loader.py (A1)
def load_xes(path: str, progress_cb=None) -> tuple[pd.DataFrame, LogInfo]: ...
def validate_log(df: pd.DataFrame) -> ValidationReport: ...

# core/durations.py (A1)
def case_durations(df: pd.DataFrame) -> pd.Series: ...   # index=case ID, nilai=Timedelta
def mean_cycle_days(df: pd.DataFrame, case_ids=None) -> float | None: ...

# core/filters_contains.py (A2)
def filter_contains(df, activity: str) -> list[str]: ...   # return case ID

# core/filters_endpoint.py (A3)
def filter_endpoint(df, activity: str) -> list[str]: ...   # return case ID

# core/filters.py (A4): helper bersama + re-export filter_contains, filter_endpoint
def get_complete_occurrences(df, activity: str) -> pd.DataFrame: ...

# analysis/*
def run_abc(df) -> list[AnalysisResult]: ...     # ex_11_7_abc.py (A2): A, B, C
def run_de(df) -> list[AnalysisResult]: ...      # ex_11_7_de.py (A3): D, E
def run_11_7(df) -> list[AnalysisResult]: ...    # ex_11_7.py (A2): run_abc + run_de
def run_11_15(df) -> AnalysisResult: ...         # A4
def run_11_18(df) -> AnalysisResult: ...         # A5
def run_11_22(df) -> AnalysisResult: ...         # A1
```

**Prinsip filter:** filter mengembalikan **daftar case ID**, bukan DataFrame yang event-nya sudah dibuang. Cycle time selalu dihitung dari log utuh untuk case terpilih (sesuai instruksi 7.1).

---

## 4. Tugas Rinci per Anggota

### 4.1 Anggota 1: Data & Core Engine + Exercise 11.22 (20%)

**Rubrik:** Import & overview (10%) + Exercise 11.22 (10%)

**A. Import dan validasi (F01)**
- [ ] `loader.py`: baca XES dengan `pm4py.read_xes`, konversi ke DataFrame, tambah kolom `_order`
- [ ] Validasi atribut wajib: case ID, `concept:name`, `time:timestamp`
- [ ] Deteksi atribut opsional: `lifecycle:transition`, `org:resource`
- [ ] Pesan error jelas untuk: file bukan XES, file rusak, atribut wajib hilang, timestamp tidak terbaca
- [ ] `LogInfo`: nama file, status impor, jumlah case, jumlah event, daftar atribut

**B. Overview (F02)**
- [ ] `overview.py`: total case, total event, frekuensi aktivitas, rentang waktu (min–max), mean cycle time
- [ ] Tabel durasi per case (bahan untuk tabel pencarian di GUI)
- [ ] Info satuan dan ketelitian (hari, desimal)

**C. Fungsi inti**
- [ ] `durations.py`: `case_durations()` = (timestamp terakhir − timestamp pertama) per case
- [ ] Dokumentasikan aturan urutan event saat timestamp sama (di `docs/definisi_filter.md`)
- [ ] `about_panel` konten: versi Python, PM4Py, dependency utama

**D. Exercise 11.22 (F06)**
- [ ] `ex_11_22.py`: case lolos jika ada pasangan posisi `i < j` dengan `O_Cancelled` di `i` dan `O_Accepted` di `j` (tidak harus bertetangga)
- [ ] Hitung jumlah case dan persentase terhadap seluruh case aktif (tampilkan denominator)
- [ ] Evidence: pasangan event pembuktian (timestamp + posisi) dan trace untuk timeline
- [ ] Jangan disamakan dengan 11.7 E (event terakhir)
- [ ] Jika membuat analisis level offer ID, beri label terpisah sebagai analisis tambahan

**Implementasi 11.22 yang efisien (saran):** per case, telusuri event berurutan, simpan penanda "sudah melihat O_Cancelled"; begitu bertemu O_Accepted setelah penanda aktif, case lolos.

**Luaran:** `loader.py`, `overview.py`, `durations.py`, `ex_11_22.py`, `test_loader.py`, `test_overview.py`, `test_durations.py`, `test_ex_11_22.py`, `docs/definisi_filter.md`, `data/README.md`

**Definition of Done:**
- Import BPIC17 berhasil dan jumlah case terbaca (referensi materi: 31.509)
- Semua tes unit A1 lolos
- Edge case 11.22: cancel→lain→accepted lolos; accepted→cancel tanpa accepted lagi tidak lolos

---

### 4.2 Anggota 2: Exercise 11.7 A, B, C (20%)

**Rubrik:** 11.7 A, B, C (3 × 6% = 18%) + unit test 11.7 (2%)

- [ ] **A**: jumlah unique case di seluruh log
- [ ] **B**: mean cycle time seluruh case (hari), memakai `case_durations()` dari A1
- [ ] **C**: successful cases = case yang **memuat setidaknya satu** `O_Accepted`; hitung jumlah dan mean cycle time
- [ ] `filters_contains.py`: `filter_contains(df, activity)` yang menghitung case **sekali** walau event muncul berkali-kali
- [ ] Output seragam `AnalysisResult` dengan daftar case ID dan evidence
- [ ] Pastikan tidak mencampur jumlah event dengan jumlah case
- [ ] Unit test: `O_Accepted` dua kali dalam satu case dihitung sekali; log kosong; case tunggal

**Pemisahan file:** A2 menulis `ex_11_7_abc.py` (fungsi `run_abc`), A3 menulis `ex_11_7_de.py` (fungsi `run_de`). A2 juga memegang penggabung `ex_11_7.py` (`run_11_7 = run_abc + run_de`), dikerjakan terakhir setelah file A3 merge.

**Luaran:** `filters_contains.py`, `ex_11_7_abc.py`, `ex_11_7.py` (penggabung), `test_ex_11_7_abc.py`, `docs/kontribusi/anggota2.md`

**Definition of Done:** hasil BPIC17 mendekati materi (A = 31.509 case, B ≈ 21,9 hari, C = 17.228 case ≈ 18,1 hari); selisih dijelaskan bila ada.

---

### 4.3 Anggota 3: Exercise 11.7 D, E + Case Explorer & Ekspor (22%)

**Rubrik:** 11.7 D, E (2 × 6% = 12%) + Case Explorer & ekspor (10%)

**A. Exercise 11.7 D dan E**
- [ ] **D**: unsuccessful = case yang **memuat** `O_Refused` (jumlah + mean cycle time)
- [ ] **E**: canceled = **event terakhir** pada trace adalah `O_Cancelled`
- [ ] `filters_endpoint.py`: `filter_endpoint(df, activity)` memakai urutan `(timestamp, _order)`
- [ ] Pastikan case yang punya `O_Cancelled` di tengah lalu ada event lain sesudahnya **tidak** dihitung canceled
- [ ] Pastikan C dan D tidak dipaksa saling eksklusif (case dengan `O_Refused` dan `O_Accepted` boleh lolos keduanya)

**B. Case Explorer (F07)**
- [ ] `case_detail.py`: `get_case_events(df, case_id)` mengembalikan event terurut (timestamp, aktivitas, lifecycle, resource)
- [ ] Fungsi pencarian ID case (substring, case-insensitive)
- [ ] Penanda validitas kategori per case (mis. "lolos 11.7 C", "lolos 11.22")

**C. Ekspor CSV (F07)**
- [ ] `exporter.py`: `export_summary(results, path)` ringkasan semua jawaban (kode, aturan, jumlah, mean, denominator, persentase)
- [ ] `export_cases(result, path)` daftar case ID terpilih + (opsional) evidence
- [ ] Setiap output mencantumkan aturan/filter, jumlah case, dan denominator
- [ ] Logika reset/re-run per analisis (state dikembalikan ke log aktif tanpa re-import)

**Luaran:** `ex_11_7_de.py` (`run_de`), `filters_endpoint.py`, `case_detail.py`, `exporter.py`, `test_ex_11_7_de.py`, `test_exporter.py`, `docs/kontribusi/anggota3.md`

**Definition of Done:** hasil BPIC17 mendekati materi (D = 3.720 case ≈ 16,8 hari; E = 4.436 case ≈ 23 hari); CSV bisa dibuka di Excel dan isinya terlacak ke case ID.

---

### 4.4 Anggota 4: Exercise 11.15 + Dokumentasi Lifecycle (20%)

**Rubrik:** 11.15 (15%) + pengujian dan dokumentasi 11.15 dan 11.22 (5%)

**A. Exercise 11.15 (F04)**
- [ ] Identifikasi cara lifecycle direpresentasikan di XES BPIC17 (nilai `lifecycle:transition`, nama aktivitas `W_Assess Potential Fraud`) dan tulis di `docs/lifecycle_bpic17.md`
- [ ] `ex_11_15.py`: hitung occurrence **berstatus complete saja**; case lolos jika jumlah ≥ 2
- [ ] Output: jumlah case, daftar case ID, **jumlah complete occurrence per case**, evidence event yang terhitung
- [ ] Contoh case bukti bahwa filter complete-only sudah diterapkan (screenshot)
- [ ] Fallback bila `lifecycle:transition` tidak ada: beri peringatan di `notes` dan jelaskan perilaku
- [ ] Bandingkan: hitungan complete-only (materi Celonis: 13) vs hitungan semua event (materi Disco: 20), jelaskan selisihnya

**B. Pengujian dan dokumentasi**
- [ ] `test_ex_11_15.py`: dijadwalkan 2× tapi complete 1× → tidak lolos; complete 2× → lolos; abort tidak dihitung
- [ ] Review `test_ex_11_22.py` buatan A1 (cek edge case di tabel Bab 8 instruksi)
- [ ] Kontribusi ke `docs/definisi_filter.md` bagian "Complete occurrence"

**C. Dependensi**
- [ ] **Prioritas hari 0 sampai 1:** tulis `get_complete_occurrences(df, activity)` di `core/filters.py` dan push lebih dulu, karena A5 (11.18) memakainya. Dokumentasikan dan jangan ubah signature setelahnya.

**Luaran:** `ex_11_15.py`, `core/filters.py` (helper `get_complete_occurrences`), `test_ex_11_15.py`, `docs/lifecycle_bpic17.md`, `docs/kontribusi/anggota4.md`

**Definition of Done:** hasil BPIC17 sesuai interpretasi complete-only (acuan materi: 13 case); selisih terhadap 20 dijelaskan; screenshot jejak case tersedia.

---

### 4.5 Anggota 5: Exercise 11.18 + GUI Lead & Integrator (18%)

**Rubrik:** 11.18 (15%) + pengujian/dokumentasi 11.18 dan laporan (3%)

**A. Exercise 11.18 (F05)**
- [ ] `ex_11_18.py`: dari occurrence complete (helper A4), kelompokkan per `(case, resource)`; case lolos jika ada resource dengan ≥ 2 complete
- [ ] **Resource kosong/NaN tidak boleh dianggap satu resource yang sama** (tangani eksplisit, catat di `notes`)
- [ ] Output: resource ID, jumlah penyelesaian oleh resource tersebut, case ID, event bukti
- [ ] Pastikan: dua complete oleh resource berbeda → lolos 11.15, tidak lolos 11.18
- [ ] `test_ex_11_18.py`

**B. GUI Lead (semua F01 sampai F07)**
- [ ] Pilih framework (PySide6 disarankan; Tkinter/CustomTkinter boleh) dan sepakati sejak minggu pertama
- [ ] `main_window.py` dengan alur: Impor XES → Overview → Pilih Latihan → Jalankan → Jawaban → Periksa Case → Ekspor
- [ ] `workers.py`: operasi berat (impor, analisis) di background thread + progress bar/status, GUI tidak freeze
- [ ] Komponen seragam: `result_panel` (rule, n_cases, mean, denominator, persentase), `case_table` (pencarian), `timeline_view`
- [ ] Panel per latihan, tombol "Buka rincian case", tombol reset/re-run
- [ ] Integrasi modul A1 sampai A4 (bersama pemilik masing-masing)

**C. QA, repo, dan dokumentasi**
- [ ] `tests/helpers.py` + `conftest.py`: builder log sintetis kecil + fixture
- [ ] `test_bpic17_reference.py`: perbandingan hasil dengan materi (marked slow, butuh file XES)
- [ ] `docs/perbandingan_hasil.md`: tabel app vs materi + penjelasan selisih
- [ ] README, `requirements.txt` (pin versi), struktur folder, petunjuk instalasi di komputer lain
- [ ] Setup repo Git, branch protection ringan, merge ke `main`
- [ ] Koordinasi laporan akhir, screenshot semua menu, rekaman demo

**Luaran:** `ex_11_18.py`, seluruh `gui/`, `workers.py`, `main.py`, `tests/helpers.py`, `conftest.py`, `test_ex_11_18.py`, `test_bpic17_reference.py`, README, `requirements.txt`, `docs/laporan/*`, `docs/kontribusi/anggota5.md`

**Definition of Done:** aplikasi jalan di komputer lain hanya dengan `pip install -r requirements.txt` + `python main.py`; seluruh checklist Lampiran A terpenuhi.

---

## 5. Tabel Kepemilikan File

| File / Folder | Pemilik | Kontributor |
|---|---|---|
| `core/loader.py`, `overview.py`, `durations.py` | A1 | - |
| `core/filters.py` (helper complete + re-export) | A4 | - |
| `core/filters_contains.py` | A2 | - |
| `core/filters_endpoint.py` | A3 | - |
| `analysis/ex_11_7_abc.py` | A2 | - |
| `analysis/ex_11_7_de.py` | A3 | - |
| `analysis/ex_11_7.py` (penggabung) | A2 | A3 (review) |
| `analysis/ex_11_15.py` | A4 | - |
| `analysis/ex_11_18.py` | A5 | A4 (helper di `core/filters.py`) |
| `analysis/ex_11_22.py` | A1 | A4 (review) |
| `explorer/`, `export/` | A3 | A5 (integrasi GUI) |
| `gui/` | A5 | Pemilik modul tiap panel |
| `tests/` | Pemilik modul masing-masing | A5 (infrastruktur) |
| `docs/laporan/` | A5 (koordinator) | Semua |

> Tidak ada file yang diedit dua orang. File yang sebelumnya dipegang bersama (filter dan 11.7) sudah dipecah per pemilik; satu-satunya titik temu adalah penggabung `ex_11_7.py` milik A2.

---

## 6. Alur Kerja Git

1. Branch per anggota: `feat/a1-core`, `feat/a2-ex117-abc`, `feat/a3-ex117-de-explorer`, `feat/a4-ex1115`, `feat/a5-gui-ex1118`
2. Commit kecil dan sering, pesan jelas (mis. `feat(ex_11_15): hitung complete occurrence`)
3. Pull request ke `main` dengan minimal satu reviewer (usulan rotasi: A1↔A2, A3↔A4, A5 mereview semua integrasi)
4. Jangan commit file `.xes` besar (masuk `.gitignore`)
5. `main` harus selalu bisa dijalankan; tes lolos sebelum merge

---

## 7. Timeline Saran

| Minggu | Aktivitas | PJ |
|---|---|---|
| **Hari 0–1** | **Fondasi bersama** (Bagian 1B): `models.py` + stub loader (A1), `get_complete_occurrences` (A4), `helpers.py` + repo (A5) | A1, A4, A5 |
| **1** | Kerjakan latihan di **Disco** (Bagian 1A), catat langkah, angka, dan case ID contoh; sepakati kontrak antarmodul (Bagian 3), setup repo, matriks kebutuhan, sketsa UI | Semua |
| **2** | **Notebook PM4Py** per latihan sampai cocok dengan Disco, lalu pindahkan ke modul `.py` tanpa GUI: loader/overview (A1), 11.7 (A2, A3), 11.15 (A4); kerangka GUI + log sintetis (A5) | A1–A5 |
| **3** | 11.18 (A5), 11.22 (A1), explorer/export (A3), unit test per modul | A1–A5 |
| **4** | Integrasi GUI: semua panel tersambung, threading dan progress | A5 + pemilik modul |
| **5** | Validasi BPIC17 vs materi, perbaikan bug, laporan, screenshot, rekaman demo | Semua (koordinator A5) |

> Sesuaikan dengan tenggat dari dosen.

---

## 8. Skenario Pengujian Wajib (Log Sintetis)

| Skenario | Hasil yang Benar | Pemilik Tes |
|---|---|---|
| `O_Accepted` dua kali dalam satu case | 11.7 C menghitung case **satu kali** | A2 |
| `O_Cancelled` di tengah, ada event lain sesudahnya | 11.7 E **tidak** menganggapnya canceled | A3 |
| Case punya `O_Refused` dan `O_Accepted` | Lolos filter C dan D (tidak eksklusif) | A2 + A3 |
| `W_Assess Potential Fraud` dijadwalkan 2×, complete 1× | 11.15 **tidak** meloloskan | A4 |
| Dua complete, resource berbeda | Lolos 11.15, **tidak** lolos 11.18 | A5 |
| Dua complete, resource sama | Lolos 11.15 dan 11.18 | A5 |
| Resource kosong pada dua complete | Tidak dianggap resource sama | A5 |
| `O_Cancelled` → aktivitas lain → `O_Accepted` | Lolos 11.22 meski tidak bertetangga | A1 |
| `O_Accepted` mendahului `O_Cancelled`, tanpa accepted sesudahnya | **Tidak** lolos 11.22 | A1 |
| Timestamp sama pada dua event | Urutan konsisten (pakai `_order`) | A1 |

---

## 9. Nilai Acuan dari Materi (untuk Validasi)

| Butir | Acuan Materi | Catatan |
|---|---|---|
| 11.7 A | 31.509 case | |
| 11.7 B | 21,9 hari | |
| 11.7 C | 17.228 case; 18,1 hari | |
| 11.7 D | 3.720 case; 16,8 hari | |
| 11.7 E | 4.436 case; 23 hari | |
| 11.15 | 13 case (Celonis, complete-only) | Disco: 20 (termasuk non-complete) |
| 11.18 | 8 (Disco) / 3 (Celonis) | Selisih tergantung definisi resource, jelaskan di laporan |
| 11.22 | Tidak ada angka acuan di materi | Hitung dari data, laporkan jumlah dan persentase |

Angka acuan adalah pembanding, **bukan** nilai yang di-hard-code. Selisih akibat interpretasi lifecycle/filter wajib dijelaskan di laporan pengujian.

---

## 10. Larangan dan Hal yang Wajib Dipatuhi

- Dilarang angka jawaban hard-coded; semua dihitung dari log yang dipilih pengguna
- Jangan buang event dari trace sebelum menghitung cycle time
- Satu case dihitung satu kali, bukan per event
- Aplikasi bisa dijalankan tanpa edit kode atau notebook
- Notebook/console hanya untuk prototipe; deliverable dan demo harus lewat **GUI**
- Angka dari Disco hanya jadi acuan pembanding, bukan nilai yang ditulis di kode
- Tampilkan versi Python/PM4Py di menu About
- Alpha/Heuristics/Inductive Miner dan Petri net **di luar** cakupan Tahap 1

---

## 11. Checklist Demo (Lampiran A)

- [ ] Aplikasi dibuka tanpa modifikasi kode
- [ ] BPIC17 XES diimpor dan overview tampil
- [ ] 11.7 A dan B dapat dijawab
- [ ] 11.7 C, D, E menampilkan filter, jumlah, dan mean durasi
- [ ] 11.15 menampilkan case dengan dua complete occurrence
- [ ] 11.18 menampilkan same-resource evidence
- [ ] 11.22 menampilkan count, persentase, dan event ordering
- [ ] Case Explorer dan ekspor CSV berfungsi
- [ ] Log sintetis untuk edge case dapat ditunjukkan
- [ ] Seluruh anggota dapat menjelaskan bagian yang dikerjakan

---

## 12. Isi Laporan Akhir (Checklist)

- [ ] Pemetaan soal → fungsi aplikasi
- [ ] Definisi filter
- [ ] Hasil BPIC17 (tabel 8 butir jawaban)
- [ ] Contoh bukti case (11.15, 11.18, 11.22)
- [ ] Pengujian unit dan perbandingan dengan materi
- [ ] Temuan dan kendala
- [ ] Kontribusi tiap anggota
- [ ] Screenshot setiap menu utama dan jejak case 11.15, 11.18, 11.22
- [ ] Rekaman/demo singkat

---

## 13. Prompt Pengerjaan per Anggota

Cara pakai: tiap anggota menyalin **Konteks Bersama (13.0)** lalu **prompt miliknya (13.1 sampai 13.5)** ke asisten AI pilihan, dalam satu pesan. Lampirkan juga PDF instruksi dan `BPIC-2017.pdf` bila asisten mendukung file. Prompt dirancang agar hasil tiap orang cocok dengan kontrak antarmodul di Bagian 3.

> Tips: minta asisten mengerjakan **satu file per giliran**, lalu jalankan tes sebelum lanjut. Hasil AI tetap harus dipahami dan diuji sendiri, karena saat demo semua anggota wajib bisa menjelaskan kodenya.

### 13.0 Konteks Bersama (tempel di awal untuk semua anggota)

````text
Aku mahasiswa Informatika, anggota kelompok 5 orang. Kami mengerjakan Proyek Tahap 1 Process Mining: aplikasi desktop Python (PM4Py + GUI) untuk menganalisis event log BPIC17 (.xes) dan menjawab Exercise Bab 11 FBPM: 11.7 (A-E), 11.15, 11.18, 11.22.

ALUR KERJA YANG DIMINTA DOSEN
1) Latihan dikerjakan dulu di Disco untuk memahami cara mendapatkan jawaban (aku akan tempel langkah dan angka hasil Disco bila perlu).
2) Lalu diterjemahkan ke PM4Py (boleh prototipe di Jupyter/console).
3) Tugas akhirnya harus berupa aplikasi GUI desktop, bukan notebook.
Catatan: Disco menghitung beberapa hal berbeda dari definisi soal (mis. 11.15 versi Disco = 20 case karena ikut menghitung event non-complete; versi complete-only = 13). Utamakan definisi di instruksi proyek, dan bantu aku menjelaskan selisihnya.

ATURAN PROYEK
- Semua jawaban dihitung dari log yang dipilih pengguna lewat aplikasi. DILARANG angka hard-coded.
- Hitung di level CASE: satu case dihitung sekali walau event pemicunya muncul berkali-kali. Jangan campur jumlah event dengan jumlah case.
- Filter mengembalikan DAFTAR CASE ID. Jangan buang event dari trace sebelum menghitung cycle time. Cycle time = timestamp event terakhir - timestamp event pertama, dalam hari.
- Alpha/Heuristics/Inductive Miner dan Petri net di luar cakupan.
- Gaya bahasa komentar/dokumentasi: Indonesia. Nama fungsi/variabel: Inggris.

KONTRAK ANTARMODUL (WAJIB DIIKUTI PERSIS)
1) Format data: satu pandas DataFrame hasil pm4py.convert_to_dataframe dengan kolom:
   - case:concept:name (case ID), concept:name (aktivitas), time:timestamp,
   - lifecycle:transition (opsional), org:resource (opsional),
   - _order (indeks urutan asli event di file, ditambahkan loader).
   Urutan event dalam trace selalu diurutkan dengan (case:concept:name, time:timestamp, _order).

2) Hasil analisis berupa dataclass:
   @dataclass
   class AnalysisResult:
       code: str                      # contoh "11.7-C"
       title: str
       rule: str                      # aturan filter dalam bahasa manusia
       n_cases: int
       denominator: int               # total case pada log aktif
       percentage: float | None       # n_cases / denominator * 100 bila relevan
       mean_cycle_days: float | None
       case_ids: list[str]
       evidence: pd.DataFrame | None  # kolom: case, aktivitas, timestamp, lifecycle, resource
       notes: list[str]

3) Signature fungsi:
   core/loader.py:     load_xes(path, progress_cb=None) -> tuple[pd.DataFrame, LogInfo]; validate_log(df) -> ValidationReport
   core/durations.py:  case_durations(df) -> pd.Series (index case ID, nilai Timedelta); mean_cycle_days(df, case_ids=None) -> float | None
   core/filters_contains.py: filter_contains(df, activity) -> list[str]   (A2)
   core/filters_endpoint.py: filter_endpoint(df, activity) -> list[str]   (A3)
   core/filters.py:    get_complete_occurrences(df, activity) -> pd.DataFrame (A4; juga re-export dua filter di atas)
   analysis/ex_11_7_abc.py: run_abc(df) -> list[AnalysisResult]   (A, B, C; A2)
   analysis/ex_11_7_de.py:  run_de(df) -> list[AnalysisResult]    (D, E; A3)
   analysis/ex_11_7.py:     run_11_7(df) -> list[AnalysisResult]  (= run_abc + run_de; A2)
   analysis/ex_11_15.py: run_11_15(df) -> AnalysisResult
   analysis/ex_11_18.py: run_11_18(df) -> AnalysisResult
   analysis/ex_11_22.py: run_11_22(df) -> AnalysisResult

STRUKTUR FOLDER
bpic17-analyzer/ { main.py, requirements.txt, README.md, data/synthetic/, 
  src/bpic17/{config.py, models.py, core/{loader,overview,durations,filters,filters_contains,filters_endpoint}.py,
  analysis/{ex_11_7,ex_11_7_abc,ex_11_7_de,ex_11_15,ex_11_18,ex_11_22}.py, explorer/case_detail.py,
  export/exporter.py, gui/{main_window,workers}.py, gui/widgets/, gui/panels/},
  tests/, docs/ }

NILAI ACUAN DARI MATERI (hanya untuk membandingkan, JANGAN di-hard-code)
11.7: A=31.509 case; B=21,9 hari; C=17.228 case/18,1 hari; D=3.720/16,8 hari; E=4.436/23 hari.
11.15: 13 (Celonis, complete-only) vs 20 (Disco, termasuk non-complete). 11.18: 8 (Disco) / 3 (Celonis).

ATURAN KOLABORASI
- Satu file satu pemilik; jangan mengedit file anggota lain. Kalau butuh fungsi anggota lain yang belum merge, buat STUB dengan signature kontrak yang sama persis (di file milikku sendiri atau di tests), lalu ganti ke import asli setelah dia merge.

CARA KERJA YANG KUMINTA
- Kerjakan satu file per giliran, beri kode lengkap yang bisa dijalankan, plus tes pytest untuk file itu.
- Pakai vectorized pandas (groupby, shift, cumsum) karena BPIC17 punya ~1,2 juta event; hindari loop Python per event bila ada alternatif yang lebih cepat.
- Jelaskan singkat keputusan desain dan edge case yang kamu tangani.
- Jika ada yang ambigu terhadap kontrak di atas, tanyakan dulu, jangan ubah kontrak sendiri.
````

### 13.1 Prompt Anggota 1: Data & Core Engine + Exercise 11.22

````text
[Tempel Konteks Bersama 13.0 di atas lebih dulu]

PERANKU: Anggota 1 (Data & Core Engine + Exercise 11.22).

PRIORITAS HARI PERTAMA: models.py, config.py, dan versi awal loader.py + durations.py harus selesai dan di-push LEBIH DULU (target 1-2 hari) karena anggota lain bergantung padanya. Boleh versi sederhana dulu, dirapikan belakangan tanpa mengubah signature.

TUGASKU, kerjakan berurutan:
1. models.py dan config.py: dataclass AnalysisResult, LogInfo, ValidationReport; konstanta nama kolom, nama aktivitas (O_Accepted, O_Refused, O_Cancelled, "W_Assess potential fraud"), dan nilai lifecycle. Perhatikan: pastikan penulisan nama aktivitas bisa dicocokkan tanpa peka huruf besar/kecil.
2. core/loader.py:
   - load_xes(path, progress_cb=None): baca XES dengan pm4py.read_xes, konversi ke DataFrame, tambah kolom _order (urutan baris asli), urutkan dengan (case, timestamp, _order), pastikan timestamp bertipe datetime timezone-aware konsisten.
   - validate_log(df): cek kolom wajib (case ID, concept:name, time:timestamp), deteksi opsional (lifecycle:transition, org:resource). Pesan error jelas untuk file bukan XES, file rusak, atribut wajib hilang, timestamp tidak terbaca.
   - LogInfo: nama file, status, jumlah case, jumlah event, daftar atribut tersedia.
3. core/durations.py: case_durations(df) dan mean_cycle_days(df, case_ids=None), hitung dari seluruh event case (min/max timestamp), output hari dengan ketelitian desimal yang bisa diatur.
4. core/overview.py: total case, total event, frekuensi aktivitas, rentang waktu, mean cycle time, tabel durasi per case.
5. analysis/ex_11_22.py: run_11_22(df).
   - Case lolos jika ada pasangan posisi i < j dengan O_Cancelled di i dan O_Accepted di j; keduanya TIDAK harus bertetangga.
   - Implementasi vectorized: per case, tandai posisi O_Cancelled pertama, lalu cek apakah ada O_Accepted dengan posisi lebih besar.
   - Output: n_cases, denominator (total case aktif), percentage, case_ids, evidence berupa pasangan event pembuktian (timestamp + posisi), dan notes.
   - Jangan samakan dengan 11.7 E (event terakhir = O_Cancelled).
6. Tes pytest (tests/test_loader.py, test_overview.py, test_durations.py, test_ex_11_22.py) dengan log sintetis kecil. Wajib mencakup: O_Cancelled -> aktivitas lain -> O_Accepted (lolos); O_Accepted mendahului O_Cancelled tanpa accepted sesudahnya (tidak lolos); timestamp sama pada dua event (urutan harus stabil via _order); file XES rusak; kolom wajib hilang.
7. Tulis docs/definisi_filter.md bagian: definisi case, cycle time, aturan urutan event saat timestamp sama, eventually follows, rumus persentase 11.22.

Mulai dari langkah 1. Tunjukkan satu file per giliran dan tunggu aku bilang lanjut.
````

### 13.2 Prompt Anggota 2: Exercise 11.7 A, B, C

````text
[Tempel Konteks Bersama 13.0 di atas lebih dulu]

PERANKU: Anggota 2 (Exercise 11.7 bagian A, B, C + filter_contains).

TUGASKU:
1. core/filters_contains.py: filter_contains(df, activity) -> list[str]
   - Mengembalikan case ID yang memuat MINIMAL SATU event dengan concept:name == activity (pencocokan nama tepat, abaikan spasi berlebih).
   - Satu case dihitung sekali walau aktivitas muncul berkali-kali. Gunakan df.loc[mask, "case:concept:name"].unique() atau setara.
   - Jangan memodifikasi df masukan; jangan membuang event.
   - File ini milikku sendiri (filter_endpoint ada di file lain milik Anggota 3).
2. analysis/ex_11_7_abc.py berisi run_abc(df) yang mengembalikan hasil A, B, C (Anggota 3 menulis ex_11_7_de.py dengan run_de). Setelah kedua file merge, aku juga menulis analysis/ex_11_7.py: run_11_7(df) = run_abc(df) + run_de(df). Rincian A-C:
   - A: jumlah unique case di seluruh log.
   - B: mean cycle time seluruh case (hari) memakai mean_cycle_days dari core/durations.py (milik Anggota 1; kalau belum ada, buat stub dengan signature sesuai kontrak).
   - C: successful = case yang memuat >= 1 O_Accepted. Hitung jumlah case dan mean cycle time kelompok tersebut. Cycle time dihitung dari log UTUH untuk case terpilih (bukan dari event yang sudah difilter).
   - Setiap fungsi mengembalikan AnalysisResult lengkap: rule (kalimat bahasa Indonesia), denominator, case_ids, evidence (event O_Accepted per case), notes.
3. tests/test_ex_11_7_abc.py dengan log sintetis:
   - O_Accepted dua kali dalam satu case -> case dihitung SEKALI;
   - log kosong; log satu case; case tanpa O_Accepted;
   - verifikasi mean cycle time dengan perhitungan manual untuk 3 case kecil (tulis hitungan manualnya di komentar tes).
4. Setelah kode selesai, buatkan checklist verifikasi: apa yang harus kucek di BPIC17 sungguhan (acuan: A=31.509; B~21,9 hari; C=17.228 case/~18,1 hari) dan kemungkinan sebab bila angkanya beda.
5. Draf bagian "kontribusi Anggota 2" untuk docs/kontribusi/anggota2.md.

Mulai dari langkah 1.
````

### 13.3 Prompt Anggota 3: Exercise 11.7 D, E + Case Explorer & Ekspor

````text
[Tempel Konteks Bersama 13.0 di atas lebih dulu]

PERANKU: Anggota 3 (Exercise 11.7 D dan E, Case Explorer, Ekspor CSV).

TUGASKU:
1. core/filters_endpoint.py: filter_endpoint(df, activity) -> list[str]
   - Case dipilih bila event TERAKHIR di trace (urut (timestamp, _order)) bernama activity.
   - Case yang punya O_Cancelled di tengah dan masih ada event sesudahnya TIDAK dipilih.
   - Vectorized: df.sort_values([...]).groupby(case).tail(1) / .last().
   - File ini milikku sendiri (filter_contains ada di file lain milik Anggota 2).
2. analysis/ex_11_7_de.py berisi run_de(df) yang mengembalikan hasil D dan E (Anggota 2 menulis ex_11_7_abc.py dan penggabung ex_11_7.py):
   - D: unsuccessful = case yang MEMUAT >= 1 O_Refused (pakai filter_contains dari core/filters_contains.py milik Anggota 2; jika belum merge, buat stub satu baris pandas dengan signature yang sama dulu). Jumlah dan mean cycle time.
   - E: canceled = event terakhir O_Cancelled. Jumlah dan mean cycle time.
   - Pastikan C dan D tidak dipaksa saling eksklusif (case dengan O_Refused dan O_Accepted boleh masuk keduanya); catat itu di notes.
   - Kembalikan AnalysisResult lengkap.
3. explorer/case_detail.py:
   - get_case_events(df, case_id) -> DataFrame terurut (timestamp, aktivitas, lifecycle, resource, posisi).
   - search_cases(case_ids, query) pencarian substring tanpa peka huruf besar/kecil.
   - case_memberships(df, case_id, results) -> daftar kode analisis yang meloloskan case itu (mis. "11.7-C", "11.22").
4. export/exporter.py:
   - export_summary(results, path): CSV ringkasan (kode, judul, aturan, n_cases, denominator, percentage, mean_cycle_days).
   - export_cases(result, path, include_evidence=False): daftar case ID terpilih, tambah evidence bila diminta; sertakan baris header aturan/filter dan denominator (atau file metadata terpisah).
   - Encoding utf-8-sig supaya terbuka benar di Excel; pemisah dan desimal konsisten.
   - Siapkan fungsi reset/re-run: state analisis kembali ke log aktif tanpa re-import (cukup fungsi murni + dokumentasi cara dipakai GUI).
5. Tes: tests/test_ex_11_7_de.py, tests/test_exporter.py. Wajib mencakup: O_Cancelled di tengah lalu ada event lain (E tidak menghitungnya); trace berakhir O_Cancelled (E menghitung); case dengan O_Refused dan O_Accepted (lolos C dan D); CSV round-trip (tulis lalu baca ulang, isi sama); pencarian ID.
6. Checklist verifikasi BPIC17 (acuan: D=3.720 case/~16,8 hari; E=4.436 case/~23 hari) dan draf docs/kontribusi/anggota3.md.

Mulai dari langkah 1.
````

### 13.4 Prompt Anggota 4: Exercise 11.15 + Dokumentasi Lifecycle

````text
[Tempel Konteks Bersama 13.0 di atas lebih dulu]

PERANKU: Anggota 4 (Exercise 11.15, helper complete occurrence, dokumentasi lifecycle, review tes 11.22).

PRIORITAS HARI PERTAMA: tulis get_complete_occurrences di core/filters.py dan push LEBIH DULU karena Anggota 5 (11.18) memakainya. Versi awal sederhana boleh, signature jangan berubah setelahnya.

TUGASKU:
1. Bantu aku merancang skrip eksplorasi kecil (explore_lifecycle.py) yang, dari file XES BPIC17, mencetak: nilai unik lifecycle:transition, nama-nama aktivitas yang mengandung "Assess" (cek persis penulisan "W_Assess potential fraud" di data), dan hitungan event per lifecycle untuk aktivitas itu. Tujuannya: mengidentifikasi bagaimana status complete direpresentasikan di XES yang dipakai. Lalu bantu aku menulis docs/lifecycle_bpic17.md dari hasilnya (aku akan tempel output skrip).
2. core/filters.py dan analysis/ex_11_15.py:
   - (di core/filters.py) get_complete_occurrences(df, activity) -> DataFrame berisi hanya event dengan concept:name == activity DAN lifecycle:transition == "complete" (pencocokan tidak peka huruf besar/kecil; spasi dirapikan). Fungsi ini dipakai juga oleh Anggota 5 untuk 11.18, jadi dokumentasikan dengan baik dan jangan ubah signature.
   - run_11_15(df): case lolos bila jumlah complete occurrence >= 2. Output AnalysisResult: n_cases, denominator, case_ids, evidence (event complete yang terhitung), dan kolom/dict jumlah complete per case (taruh di evidence atau notes yang terstruktur).
   - Fallback bila kolom lifecycle:transition tidak ada: jangan crash; tambahkan peringatan di notes bahwa semua event aktivitas dianggap complete, dan beri tanda hasil mungkin berbeda dari definisi soal.
   - Sertakan di notes perbandingan: hitungan complete-only vs hitungan semua event aktivitas (untuk menjelaskan selisih 13 vs 20 di materi).
3. tests/test_ex_11_15.py (log sintetis): dijadwalkan 2x tetapi complete 1x (tidak lolos); complete 2x (lolos); 1 complete + 1 abort/withdraw (tidak lolos); nama aktivitas beda huruf besar/kecil; log tanpa kolom lifecycle (fallback + peringatan).
4. Review tests/test_ex_11_22.py milik Anggota 1: aku akan tempel filenya; periksa apakah semua edge case tabel Bab 8 instruksi tercakup dan beri saran tes tambahan.
5. Kontribusi bagian "Complete occurrence" di docs/definisi_filter.md dan draf docs/kontribusi/anggota4.md.
6. Siapkan skenario screenshot bukti: kasus apa di BPIC17 yang sebaiknya kutunjukkan untuk membuktikan filter complete-only berjalan.

Mulai dari langkah 1.
````

### 13.5 Prompt Anggota 5: Exercise 11.18 + GUI Lead & Integrator

````text
[Tempel Konteks Bersama 13.0 di atas lebih dulu]

PERANKU: Anggota 5 (Exercise 11.18, GUI Lead, integrasi, QA, README, laporan).

TUGASKU, kerjakan berurutan:
1. analysis/ex_11_18.py: run_11_18(df)
   - Pakai get_complete_occurrences(df, "W_Assess potential fraud") dari core/filters.py milik Anggota 4 (jika belum merge, buat stub dengan signature yang sama dulu).
   - Per (case, resource): hitung jumlah complete. Case lolos bila ada resource dengan >= 2 complete.
   - Resource kosong/NaN/string kosong TIDAK boleh dianggap satu resource yang sama: kecualikan dari pengelompokan dan catat jumlahnya di notes.
   - Output: n_cases, denominator, case_ids, evidence (resource ID, jumlah penyelesaian oleh resource itu, case ID, event bukti), notes.
   - tests/test_ex_11_18.py: dua complete resource berbeda (lolos 11.15, tidak lolos 11.18); dua complete resource sama (lolos keduanya); dua complete dengan resource kosong (tidak lolos); tiga complete dengan dua resource sama (lolos).
2. tests/helpers.py dan conftest.py: builder log sintetis (fungsi make_log([...case, aktivitas, lifecycle, resource, timestamp...]) -> DataFrame berformat kontrak, termasuk kolom _order) dan fixture pytest yang dipakai semua anggota.
3. GUI (pilih PySide6): 
   - gui/workers.py: worker QThread/QRunnable generik dengan sinyal progress, finished, error; dipakai untuk impor XES dan setiap analisis agar GUI tidak freeze.
   - gui/main_window.py: navigasi sidebar/tab dengan alur Impor XES -> Overview -> Pilih Latihan -> Jalankan -> Jawaban -> Periksa Case -> Ekspor. Status bar menampilkan file aktif, jumlah case/event, dan pesan proses.
   - gui/widgets/result_panel.py (menampilkan rule, n_cases, mean_cycle_days, denominator, persentase, notes dari AnalysisResult), case_table.py (tabel case + kolom pencarian ID), timeline_view.py (urutan event satu case).
   - gui/panels/: dataset_panel, overview_panel, ex_11_7_panel, ex_11_15_panel, ex_11_18_panel, ex_11_22_panel, explorer_panel, export_panel, about_panel (versi Python, PM4Py, dependency). Setiap panel memanggil fungsi analisis lewat worker, punya tombol Jalankan, Reset/Re-run, dan "Buka rincian case".
   - Panel 11.7 menampilkan kelima jawaban A-E; panel 11.22 menampilkan jumlah, persentase, dan timeline urutan O_Cancelled -> O_Accepted.
   Bangun GUI lebih dulu dengan AnalysisResult MOCK (data palsu bertipe dataclass kontrak) supaya tidak menunggu modul lain; sambungkan ke fungsi asli setelah masing-masing merge.
   Kerjakan GUI bertahap: kerangka kosong dulu, lalu dataset_panel + worker impor, lalu satu panel latihan sebagai pola, baru sisanya.
4. main.py, requirements.txt (pin versi pm4py, pandas, PySide6, pytest), README (instalasi, menjalankan, struktur folder, petunjuk penggunaan).
5. tests/test_bpic17_reference.py: tes yang dilewati otomatis bila file XES tidak ada, membandingkan hasil dengan nilai acuan materi dengan toleransi, dan MENCETAK selisih (bukan gagal keras) untuk 11.15/11.18 karena tergantung interpretasi lifecycle.
6. docs/perbandingan_hasil.md (tabel aplikasi vs materi + penjelasan selisih), docs/ui_flow.md, kerangka docs/laporan/laporan_tahap1.md sesuai daftar isi di instruksi bagian 10, dan draf docs/kontribusi/anggota5.md.

Mulai dari langkah 1, lalu tanya aku sebelum masuk ke GUI.
````

### 13.6 Prompt Integrasi (dipakai Anggota 5 saat menggabungkan)

````text
[Tempel Konteks Bersama 13.0 di atas lebih dulu]

Aku Anggota 5, sedang mengintegrasikan modul anggota lain. Aku akan tempel kode modul satu per satu. Untuk setiap modul:
1. Cek kepatuhan terhadap kontrak (signature, format DataFrame, dataclass AnalysisResult, pemisahan level case vs event).
2. Cari bug logika: case dihitung ganda, event dibuang sebelum hitung cycle time, resource kosong dianggap sama, lifecycle tidak difilter, urutan event tanpa _order.
3. Cari masalah kinerja untuk ~1,2 juta event dan sarankan perbaikan vectorized.
4. Beri daftar perubahan minimal (diff) agar cocok dengan kontrak, tanpa menulis ulang total.
5. Beri tes sintetis tambahan yang belum tercakup.
Jawab ringkas, urutkan temuan dari yang paling berbahaya.
````

### 13.7 Prompt Menerjemahkan Langkah Disco ke PM4Py (dipakai semua anggota di tahap 2)

````text
[Tempel Konteks Bersama 13.0 di atas lebih dulu]

Aku sudah mengerjakan latihan [ISI: mis. 11.7 C] di Disco. Catatanku:
- Langkah filter di Disco: [TEMPEL LANGKAH]
- Hasil: [jumlah case] case, mean case duration [angka]
- Contoh case ID yang lolos: [3-5 ID]

Bantu aku:
1. Terjemahkan langkah Disco itu menjadi logika filter level case (pandas DataFrame sesuai kontrak) dan tulis sel-sel Jupyter Notebook yang bisa kujalankan berurutan: baca XES -> siapkan kolom _order -> filter -> hitung jumlah case dan mean cycle time (hari) -> tampilkan case ID contoh.
2. Tambahkan sel pembanding otomatis dengan angka Disco-ku (tampilkan selisih, jangan di-hard-code ke dalam fungsi).
3. Jika hasil berbeda dari Disco, daftar kemungkinan penyebab (lifecycle, case dihitung per event, urutan timestamp sama, resource kosong, perbedaan definisi filter) dan beri sel diagnosa untuk mengeceknya.
4. Setelah cocok, ubah logika notebook menjadi fungsi murni di modul .py sesuai signature kontrak, plus tes pytest dengan log sintetis kecil.
5. Beri catatan bagian mana yang nanti dipanggil dari GUI (lewat worker/background thread).

Kerjakan langkah 1 dulu dan tunggu hasilku sebelum lanjut.
````
