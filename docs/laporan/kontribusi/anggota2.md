# Kontribusi Anggota 2

Peran: **`filter_contains` + Exercise 11.7 A–C + penggabung 11.7**.

## File yang dikerjakan

| File | Isi |
|---|---|
| `src/bpic17/core/filters_contains.py` | `filter_contains` untuk Case ID unik berdasarkan activity |
| `src/bpic17/analysis/ex_11_7_abc.py` | `run_abc` untuk 11.7 A, B, C |
| `src/bpic17/analysis/ex_11_7.py` | `run_11_7` = `run_abc` (A2) + `run_de` (A3) |
| `tests/test_ex_11_7_abc.py` | Test unit A2 dengan log sintetis |
| `tests/test_ex_11_7_abc_bpic17.py` | Test integrasi pada dataset BPIC17 asli |
| `scripts/analyze_a2_ex117_abc.py` | Script reproduksi analisis dan artefak validasi |
| `notebooks/a2_ex117_abc.ipynb` | Prototipe dan validasi A/B/C serta `run_11_7` |
| `docs/laporan/analisis_a2_ex117_abc.md` | Laporan hasil dan perbandingan acuan |
| `docs/laporan/kontribusi/anggota2.md` | Laporan kontribusi ini |

## Implementasi

- **`filter_contains`** mencocokkan nama activity secara tepat dan
  case-sensitive setelah spasi tepi dibersihkan. Case ID yang dikembalikan
  unik, mengikuti urutan kemunculan pertama, tanpa mengubah DataFrame dan
  tanpa menghapus event.
- **11.7 A** menghitung Case ID unik; setiap case dihitung satu kali.
- **11.7 B** menghitung mean cycle time seluruh case dalam hari memakai
  `mean_cycle_days` A1.
- **11.7 C** memilih case yang memuat `O_Accepted`, menghitung jumlah case,
  persentase terhadap seluruh case, dan mean cycle time dari trace utuh.
  Evidence memuat semua event `O_Accepted` dengan `position` 0-based pada trace
  asli dan `role="trigger"`.
- **`_mean_or_none`** mengubah mean non-finite dari A1 menjadi `None` agar
  kontrak `AnalysisResult` tetap konsisten dan memberi catatan saat timestamp
  tidak valid.
- **`run_11_7`** hanya menggabungkan hasil A2 dan A3; tidak menduplikasi logika
  D/E.

## Tes yang ditulis

- `tests/test_ex_11_7_abc.py`
  - case unik dihitung sekali;
  - mean cycle time seluruh case;
  - case `O_Accepted`, beberapa `O_Accepted`, dan tanpa `O_Accepted`;
  - log kosong, case tunggal, dan case satu event;
  - durasi C memakai seluruh trace;
  - evidence, posisi, dan `role="trigger"`;
  - DataFrame tidak berubah;
  - `filter_contains` exact, case-sensitive, unik, dan urutan kemunculan
    pertama;
  - timestamp tidak valid menghasilkan mean `None` dan catatan;
  - `run_11_7` memakai `run_abc` + `run_de` tanpa duplikasi.
- `tests/test_ex_11_7_abc_bpic17.py`
  - kontrak kolom dan timestamp dataset asli;
  - A cocok dengan `nunique()` Case ID;
  - B cocok dengan `pm4py.get_all_case_durations(..., business_hours=False)`;
  - C cocok dengan `filter_contains` dan span `max − min` per case;
  - evidence C mencakup setiap case dan posisi event yang benar;
  - `run_11_7` terintegrasi dengan `run_de` A3 dan filter D/E.

## Hasil validasi BPIC17

Dataset: `datasets/BPI Challenge 2017.xes.gz` (29.658.747 byte, 1.202.267
event, 31.509 case, 26 activity). Hasil di bawah berasal dari eksekusi ulang
pada 22 November 2026.

| Butir | Hasil |
|---|---:|
| 11.7 A | 31.509 case |
| 11.7 B | 21,899605591087365 hari |
| 11.7 C jumlah | 17.228 case |
| 11.7 C persentase | 54,67644165159161% |
| 11.7 C mean | 18,134256890657383 hari |
| Evidence C | 17.228 baris |
| Mean case tanpa `O_Accepted` (pembanding deskriptif) | 26,441964488293983 hari |

Interpretasi: 54,68% case memuat `O_Accepted`; mean cycle time kelompok ini
lebih pendek daripada mean seluruh case. Angka pembanding kelompok tanpa
`O_Accepted` hanya deskriptif dan tidak dipakai untuk klaim sebab akibat.

Perintah dan hasil:

```text
py -3.12 scripts/analyze_a2_ex117_abc.py
Events         : 1,202,267
Cases          : 31,509
O_Accepted     : 17,228 case
11.7-A: n_cases=31,509 ...
11.7-B: n_cases=31,509 ... mean_cycle_days=21.899605591087365 ...
11.7-C: n_cases=17,228 ... percentage=54.67644165159161 ...
        mean_cycle_days=18.134256890657383 ... evidence=17,228

py -3.12 -m pytest tests/test_ex_11_7_abc.py -q
27 passed

py -3.12 -m pytest tests/test_ex_11_7_abc_bpic17.py -q
6 passed, 1 warning

py -3.12 -m pytest -q
103 passed, 3 skipped, 0 failed (106 collected)
```

Pemeriksaan independen di luar `run_abc` (span `max − min` per case) memberi
mean 21,899605591087365 dan 18,134256890657383 hari, dengan selisih 0,0 hari.
Pemeriksaan itu juga memastikan himpunan Case ID C sama dengan
`filter_contains(O_Accepted)` dan D/E sama dengan hasil filter A3.

Perbandingan dengan acuan ada di
`docs/laporan/analisis_a2_ex117_abc.md`. Selisih B dan C berada dalam rentang
pembulatan acuan satu desimal; jumlah A dan C sama persis.

## Dependensi

- **A1** — `bpic17.core.loader.load_xes` untuk file `.xes` dan
  `bpic17.core.durations.mean_cycle_days` untuk durasi. Keduanya tersedia dan
  dipakai langsung, bukan shim.
- **A3** — `bpic17.analysis.ex_11_7_de.run_de` untuk D/E melalui `run_11_7`.
  Integrasi diuji pada log sintetis dan dataset asli.
- **A4/A5** — tidak menjadi dependensi A/B/C. `run_11_18` dan GUI belum
  selesai, tetapi tidak memengaruhi validasi A2.

## Kendala dan batas kepemilikan

- `load_xes` A1 hanya menerima `.xes`; dataset `.xes.gz` dibaca lewat PM4Py
  lalu dinormalisasi ke kontrak A1 oleh script/notebook A2.
- `scripts/explore_lifecycle.py` A4 masih gagal pada `.xes.gz` karena hanya
  menangkap `NotImplementedError`; `load_xes` kini melempar `ValueError` untuk
  ekstensi non-`.xes`. File tersebut tidak diubah karena milik A4.
- Unit test A4 masih memakai duration test double; tidak diubah karena di luar
  kepemilikan A2.
- Jupyter/nbconvert tidak terpasang; notebook divalidasi dengan harness
  `exec` (5/5 code cell berhasil).
- Perubahan belum di-commit dan belum di-push.

## Review

- Tidak ada PR.
- Fokus review: kontrak `filter_contains`, konsistensi evidence C, penggunaan
  helper durasi A1, dan integrasi `run_11_7` dengan `run_de` A3.

## Tahap 2 — Process Discovery (F09)

Peran tambahan: **Alpha Miner + Inductive Miner lewat PM4Py, kontrak data,
preprocessing, dan state discovery**.

### File yang dikerjakan

| File | Isi |
|---|---|
| `src/bpic17/models.py` | `PreparedLog`, `ModelResult`, `MetricValue`, `QualityReport` (ditambahkan tanpa mengubah dataclass A1) |
| `src/bpic17/mining/preprocess.py` | `prepare_log`, `normalize_mapping`, `DEFAULT_MAPPING` |
| `src/bpic17/mining/discovery.py` | `run_alpha`, `run_inductive`, `DiscoveryError`, `model_structure_counts`, `format_marking` |
| `src/bpic17/gui/state.py` | `data_generation`, `prepared_log`, `model_results`, `set_column_mapping`, `set_prepared_log`, `set_model_result`, `clear_models`, signal `prepared_changed`/`models_changed` |
| `tests/test_mining_contract.py` | kontrak dataclass dan isolasi impor |
| `tests/test_mining_preprocess.py` | preprocessing, signature, warning lifecycle |
| `tests/test_mining_discovery.py` | kedua miner, parameter, waktu, error, helper |
| `tests/test_gui_state_mining.py` | simpan/buang hasil dan penolakan hasil basi |
| `tests/test_mining_sepsis_slow.py` | validasi Sepsis penuh (slow) |
| `scripts/validate_a2_discovery.py` | reproduksi angka dan bukti signature |
| `docs/laporan/analisis_a2_f09_discovery.md` | laporan hasil dan batasan |

### Implementasi

- `prepare_log` mengonversi log **sekali** menjadi `EventLog` PM4Py dan
  menghasilkan signature SHA-256 dari pemetaan kolom, jumlah case/event, dan
  isi kolom case/activity/timestamp (kolom yang masuk ke model). Filter yang
  mengubah ketiga kolom itu otomatis mengubah signature; perubahan hanya pada
  kolom yang tidak dipakai model tidak membuang hasil.
- `run_alpha` memakai Alpha Miner default; `run_inductive` memakai
  `noise_threshold=0.0`. Waktu discovery diukur hanya di sekitar pemanggilan
  algoritma dan versi PM4Py dicatat di setiap hasil.
- `warnings` diisi saat `lifecycle:transition` memiliki lebih dari satu nilai.
- `AppState` menyimpan hasil per algoritma dan menolak hasil yang generasi
  datanya atau signature-nya sudah basi. Dataset, filter, atau pemetaan kolom
  berubah → prepared log dan hasil model dibuang. `set_prepared_log` mewajibkan
  `generation`, dan prepared log dengan signature berbeda membuang hasil lama.

### Hasil Sepsis

| Model | Place | Transition | Arc | Waktu discovery |
|---|---:|---:|---:|---:|
| Alpha Miner (default) | 6 | 16 | 34 | 0,0172 s |
| Inductive Miner (`noise_threshold=0.0`) | 39 | 50 | 116 | 0,5348 s |

Log: 1.050 case, 15.214 event, 16 aktivitas, PM4Py 2.7.23.13. Filter
`Admission IC` mengubah signature dan membuat model lama tidak cocok
(lihat `docs/laporan/analisis_a2_f09_discovery.md`).

### Tes Tahap 2

```text
pytest tests/test_mining_contract.py -q    -> 7 passed
pytest tests/test_mining_preprocess.py -q  -> 27 passed
pytest tests/test_mining_discovery.py -q   -> 13 passed
pytest tests/test_gui_state_mining.py -q   -> 20 passed
pytest tests/test_mining_sepsis_slow.py -q -> 4 passed
```

### Kendala Tahap 2

- PM4Py terpasang 2.7.23.13, bukan 2.7.23.16 seperti di dokumen rencana;
  seluruh API diverifikasi langsung pada versi terpasang dan versi aktual
  dicatat per hasil.
- `mining/quality.py` dan `mining/__init__.py` sudah menjadi milik A4 di
  `main`; A2 tidak menimpa file tersebut. `_contract.py` A4 otomatis memakai
  dataclass A2 di `bpic17.models`.
- Halaman Discovery (`gui/panels/discovery_panel.py`, `gui/main_window.py`)
  adalah milik A5 dan tidak dibuat di branch ini.
- `ColumnMapping` A1 belum tersedia di `main`; `normalize_mapping` menerima
  objek ber-atribut `case_id`/`activity`/`timestamp` agar integrasi nanti
  tidak mengubah modul A2.
