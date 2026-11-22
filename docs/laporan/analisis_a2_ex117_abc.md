# Analisis Exercise 11.7 A, B, C — Anggota 2

Dokumen ini mencatat proses analisis, hasil aktual, dan perbandingan terhadap
angka acuan untuk Exercise 11.7 A, B, dan C. Analisis dilakukan dengan
**Python + PM4Py + Pandas** dan dapat dijalankan dari terminal VS Code.
**Disco tidak digunakan** sebagai dependensi maupun alat wajib.

Ruang lingkup dokumen ini hanya 11.7 A, B, C, `filter_contains`, dan penggabung
`run_11_7`. Analisis 11.7 D/E, 11.15, 11.18, 11.22, GUI, process map, dan
algoritma discovery bukan pekerjaan A2; hasil D/E hanya ditampilkan sebagai
bukti integrasi.

## 1. Environment dan dataset

| Item | Nilai |
|---|---|
| Python | 3.12.4 |
| pandas | 3.0.3 |
| PM4Py | 2.7.23.13 |
| pytest | 8.4.2 |
| Dataset | `datasets/BPI Challenge 2017.xes.gz` |
| Ukuran file | 29.658.747 byte |
| Jumlah event | 1.202.267 |
| Jumlah case | 31.509 |
| Jumlah activity | 26 |
| Rentang timestamp | 2016-01-01 09:51:15.304 UTC — 2017-02-01 14:11:03.499 UTC |

Script reproduksibel: `scripts/analyze_a2_ex117_abc.py`.

```powershell
py -3.12 scripts/analyze_a2_ex117_abc.py
```

Dataset yang tersedia berbentuk `.xes.gz`. `load_xes` milik A1 saat ini hanya
menerima file `.xes`, sehingga script membaca `.xes.gz` lewat PM4Py lalu
menormalkan DataFrame ke kontrak A1. Untuk file `.xes`, script memakai
`load_xes` A1 secara langsung. Tidak ada shim durasi: hasil B dan C memakai
`bpic17.core.durations.mean_cycle_days` milik A1 yang sebenarnya. Penggabung
`run_11_7` juga memakai `run_de` milik A3 yang sebenarnya.

## 2. Pemeriksaan atribut

Kolom wajib yang diperiksa:

| Kolom | Status | Missing |
|---|---|---|
| `case:concept:name` | ada | 0 |
| `concept:name` | ada | 0 |
| `time:timestamp` | ada | 0 |

Kolom opsional:

| Kolom | Status | Missing |
|---|---|---|
| `lifecycle:transition` | ada | 0 |
| `org:resource` | ada | 0 |

Atribut lain yang tersedia antara lain `Action`, `EventOrigin`, `EventID`,
`case:LoanGoal`, `case:ApplicationType`, `case:RequestedAmount`,
`FirstWithdrawalAmount`, `NumberOfTerms`, `Accepted`, `MonthlyCost`, `Selected`,
`CreditScore`, `OfferedAmount`, dan `OfferID`. Beberapa atribut tingkat offer
memang kosong pada event yang tidak relevan; kolom wajib untuk analisis tidak
memiliki nilai kosong.

Sebaran lifecycle:

| Lifecycle | Jumlah event |
|---|---:|
| `complete` | 475.306 |
| `suspend` | 215.402 |
| `schedule` | 149.104 |
| `start` | 128.227 |
| `resume` | 127.160 |
| `ate_abort` | 85.224 |
| `withdraw` | 21.844 |

Sepuluh activity terbanyak:

| Activity | Jumlah event |
|---|---:|
| `W_Validate application` | 209.496 |
| `W_Call after offers` | 191.092 |
| `W_Call incomplete files` | 168.529 |
| `W_Complete application` | 148.900 |
| `W_Handle leads` | 47.264 |
| `O_Create Offer` | 42.995 |
| `O_Created` | 42.995 |
| `O_Sent (mail and online)` | 39.707 |
| `A_Validating` | 38.816 |
| `A_Create Application` | 31.509 |

Kontrak DataFrame A1 diterapkan sebagai berikut:

1. Tiga kolom wajib divalidasi; analisis berhenti jika ada yang hilang.
2. `_order` ditambahkan dari urutan baris asli untuk dataset `.xes.gz` karena
   DataFrame hasil PM4Py belum memilikinya. `load_xes` A1 sudah menambahkan
   `_order` untuk file `.xes`.
3. `time:timestamp` dikonversi ke datetime UTC; jumlah timestamp tidak valid
   diperiksa dan harus 0.
4. DataFrame diurutkan berdasarkan case, timestamp, lalu `_order` dengan
   stable sort.
5. Tidak ada event yang dihapus dan DataFrame masukan tidak dimutasi.

Detail lengkap pemeriksaan atribut tersimpan di
`exports/a2_ex117_abc/attribute_report.json`.

## 3. Metode perhitungan

### 11.7 A — total case

- Ambil Case ID unik dari log aktif.
- Setiap Case ID dihitung satu kali.
- Denominator adalah seluruh case pada log aktif.
- Persentase 100% untuk log tidak kosong.

### 11.7 B — rata-rata cycle time seluruh case

- Durasi setiap case = timestamp event terakhir − timestamp event pertama.
- Rata-rata dihitung dari seluruh case dan dinyatakan dalam hari.
- Perhitungan memanggil `core.durations.mean_cycle_days` milik A1.
- Jika mean tidak valid (misalnya seluruh timestamp case tidak terbaca),
  `_mean_or_none` mengubah nilai non-finite menjadi `None` dan menambahkan
  catatan pada hasil.

### 11.7 C — case dengan `O_Accepted`

- Pilih Case ID unik yang memiliki minimal satu event `O_Accepted`.
- Case dengan beberapa `O_Accepted` tetap dihitung satu kali.
- Cycle time memakai **seluruh trace** case, bukan hanya event `O_Accepted`.
- Denominator adalah seluruh case pada log aktif.
- Evidence memuat semua event `O_Accepted` pada case terpilih, dengan
  `role="trigger"` dan `position` 0-based pada trace utuh.

### `filter_contains`

- Nama activity dicocokkan secara **tepat dan case-sensitive** setelah spasi
  tepi dibersihkan.
- Case ID yang dikembalikan unik dan mengikuti urutan kemunculan pertama.
- DataFrame masukan tidak diubah dan tidak ada event yang dihapus.

### `run_11_7`

`run_11_7(df)` menggabungkan `run_abc(df)` milik A2 dengan `run_de(df)` milik
A3. Tidak ada logika D/E yang diduplikasi di modul A2.

## 4. Hasil aktual

| Butir | Hasil |
|---|---:|
| 11.7 A — total case | 31.509 |
| 11.7 B — mean cycle time | 21,899605591087365 hari |
| 11.7 C — jumlah case `O_Accepted` | 17.228 |
| 11.7 C — denominator | 31.509 |
| 11.7 C — persentase | 54,67644165159161% |
| 11.7 C — mean cycle time trace utuh | 18,134256890657383 hari |
| `filter_contains(df, "O_Accepted")` | 17.228 case |
| Evidence 11.7 C | 17.228 baris |

Hasil di atas dihasilkan ulang pada 22 November 2026 dengan environment yang
tercantum di Bagian 1, helper durasi A1, dan `run_de` A3 yang sudah tersedia.
Jumlah baris artefak juga diperiksa langsung:

| File | Baris data |
|---|---:|
| `11_7_a_case_ids.csv` | 31.509 |
| `11_7_b_case_ids.csv` | 31.509 |
| `11_7_c_case_ids.csv` | 17.228 |
| `11_7_c_evidence.csv` | 17.228 |

Pemeriksaan independen di luar `run_abc` memberi hasil yang sama persis:
mean seluruh case dari `groupby(case_id)[timestamp].agg(["min", "max"])`
adalah 21,899605591087365 hari, dan mean case `O_Accepted` adalah
18,134256890657383 hari (selisih 0,0 hari terhadap hasil modul).

### Interpretasi hasil

- 17.228 dari 31.509 case (54,68%) memuat minimal satu `O_Accepted`.
- Pada dataset ini setiap case yang lolos C memiliki tepat satu event
  `O_Accepted`, sehingga jumlah evidence sama dengan jumlah case (17.228).
- Mean cycle time case `O_Accepted` (18,13 hari) lebih pendek daripada mean
  seluruh case (21,90 hari). Sebagai pembanding deskriptif, 14.281 case tanpa
  `O_Accepted` memiliki mean 26,44 hari.
- Perbedaan tersebut hanya deskriptif dan tidak menunjukkan hubungan sebab
  akibat. Analisis ini tidak mengklaim bahwa `O_Accepted` mempercepat proses;
  case yang tidak selesai atau berakhir `O_Cancelled`/`O_Refused` dapat
  memiliki trace lebih panjang.

### Bukti integrasi `run_11_7`

`run_11_7` dijalankan pada dataset asli dan menghasilkan lima butir. D/E adalah
hasil A3 dan hanya dicatat di sini sebagai bukti bahwa penggabung memakai
`run_de` yang sebenarnya, bukan duplikasi logika A2.

| Butir | Jumlah case | Denominator | Persentase | Mean cycle time | Evidence |
|---|---:|---:|---:|---:|---:|
| 11.7-D — memuat `O_Refused` | 3.720 | 31.509 | 11,806150623631344% | 16,877526239536664 hari | 4.695 |
| 11.7-E — event terakhir `O_Cancelled` | 4.436 | 31.509 | 14,078517249039956% | 23,51044647530308 hari | 4.436 |

Angka D/E konsisten dengan acuan materi A3 (D ≈ 16,8 hari; E ≈ 23 hari).


## 5. Perbandingan dengan angka acuan

Angka acuan hanya dicatat di dokumentasi ini dan tidak ditulis ke kode produksi
maupun script analisis.

| Butir | Acuan | Hasil aktual | Selisih | Penjelasan |
|---|---:|---:|---:|---|
| 11.7 A | 31.509 case | 31.509 case | 0 | Sama persis. |
| 11.7 B | ±21,9 hari | 21,899605591087365 hari | −0,000394408912635 hari (≈ −34 detik) | Acuan hanya satu desimal; selisih jauh di bawah pembulatan 0,1 hari. |
| 11.7 C jumlah | 17.228 case | 17.228 case | 0 | Sama persis. |
| 11.7 C mean | ±18,1 hari | 18,134256890657383 hari | +0,034256890657383 hari (≈ +49,3 menit) | Acuan hanya satu desimal; selisih masih di bawah pembulatan 0,1 hari. |

Tidak ada indikasi perbedaan definisi untuk A dan C. Untuk B dan C, selisih
mean sepenuhnya berada dalam rentang pembulatan angka acuan satu desimal.
Persentase 11.7 C (54,6764%) tidak memiliki acuan angka di PRD dan disajikan
sebagai informasi tambahan.

### Checklist verifikasi BPIC17

| Yang dicek | Nilai yang diharapkan | Nilai aktual |
|---|---:|---:|
| 11.7 A | 31.509 case | 31.509 |
| 11.7 B | ±21,9 hari | 21,899605591087365 |
| 11.7 C jumlah | 17.228 case | 17.228 |
| 11.7 C mean | ±18,1 hari | 18,134256890657383 |

Jika angka berbeda, periksa hal berikut sebelum mengubah kode:

1. Apakah `filter_contains` mencocokkan activity secara tepat dan
   case-sensitive setelah spasi tepi dibersihkan.
2. Apakah case dengan beberapa `O_Accepted` dihitung satu kali, tetapi semua
   event `O_Accepted` tetap masuk evidence.
3. Apakah cycle time C memakai seluruh trace, bukan hanya event
   `O_Accepted`.
4. Apakah denominator memakai seluruh case pada log aktif, bukan hanya case
   yang lolos filter.
5. Apakah timestamp sudah UTC dan urutan memakai `(case, timestamp, _order)`.
6. Apakah dataset yang dibaca adalah versi BPIC17 yang sama (31.509 case,
   1.202.267 event).


## 6. Penyimpanan Case ID dan evidence

Script menyimpan artefak validasi ke `exports/a2_ex117_abc/` (folder ini
di-gitignore, jadi tidak masuk commit):

| File | Isi | Baris data |
|---|---|---:|
| `11_7_a_case_ids.csv` | Case ID hasil 11.7 A | 31.509 |
| `11_7_b_case_ids.csv` | Case ID yang dipakai 11.7 B | 31.509 |
| `11_7_c_case_ids.csv` | Case ID dengan `O_Accepted` | 17.228 |
| `11_7_c_evidence.csv` | Evidence event `O_Accepted` | 17.228 |
| `summary.csv` | Ringkasan A/B/C | 3 |
| `attribute_report.json` | Pemeriksaan atribut, environment, dan ringkasan hasil | — |

Kolom evidence: `case_id`, `activity`, `timestamp`, `lifecycle`, `resource`,
`position`, `role`. Untuk 11.7 A dan B, evidence tidak berlaku sehingga bernilai
`None`; yang disimpan adalah daftar Case ID. Artefak ini adalah keluaran
validasi A2, bukan modul ekspor produksi A3.

## 7. Validasi

### Unit test A2

```text
py -3.12 -m pytest tests/test_ex_11_7_abc.py -q
27 passed in 1.51s
```

Test unit memakai log sintetis dan tidak memakai angka acuan BPIC17. Cakupan
antara lain:

- case unik dihitung sekali;
- mean cycle time seluruh case;
- case `O_Accepted`;
- beberapa `O_Accepted` dalam satu case;
- tidak ada `O_Accepted`;
- log kosong;
- case tunggal dan case satu event;
- durasi 11.7 C memakai seluruh trace;
- evidence dengan `role="trigger"` dan posisi trace utuh;
- DataFrame tidak berubah;
- `filter_contains` exact, case-sensitive, unik, urutan kemunculan pertama;
- timestamp tidak valid menghasilkan mean `None` dan catatan;
- `run_11_7` memanggil `run_abc` lalu `run_de` tanpa menduplikasi logika;
- `run_11_7` pada log kosong mengembalikan lima hasil kosong tanpa error.

### Validasi dataset asli

```text
py -3.12 -m pytest tests/test_ex_11_7_abc_bpic17.py -q
6 passed, 1 warning in 191.26s (0:03:11)
```

Peringatan berasal dari PM4Py yang menyarankan paket opsional `r4pm`; tidak
menggagalkan test.

Test integrasi membaca XES asli dan memeriksa hasil A/B/C tanpa memuat angka
acuan sama sekali. Semua ekspektasi dihitung dari dataset yang sedang dibaca:

- **A** — `n_cases` sama dengan `nunique()` Case ID, tanpa duplikat di
  `case_ids`, dan himpunan Case ID sama dengan himpunan Case ID dataset.
- **B** — mean cycle time dibandingkan dengan API independen PM4Py
  `get_all_case_durations(..., business_hours=False)`, toleransi relatif `1e-9`.
- **C** — jumlah dan urutan Case ID sama dengan `filter_contains`, denominator
  sama dengan seluruh case, persentase konsisten, dan mean cycle time sama
  dengan span `max − min` per case yang dihitung langsung dari dataset.
- **Evidence C** — satu baris per event `O_Accepted` pada dataset, himpunan
  case sama dengan `filter_contains`, dan `position` sama dengan posisi
  0-based event pada trace utuh.
- **`run_11_7`** — lima hasil A–E dihasilkan, A–C sama dengan `run_abc`, D
  memakai `filter_contains(O_Refused)`, dan E memakai
  `filter_endpoint(O_Cancelled)` milik A3.

### Validasi notebook dan kompilasi

Notebook `notebooks/a2_ex117_abc.ipynb` divalidasi dengan menjalankan seluruh
code cell memakai Python `exec` karena Jupyter/nbconvert tidak terpasang di
environment ini. Hasil validasi: 5 dari 5 code cell berhasil dieksekusi
(`cell 2`–`cell 6` OK), termasuk pemuatan dataset asli dan `run_11_7`.

```text
py -3.12 -m compileall -q src tests scripts main.py
OK
```

### Suite penuh

```text
py -3.12 -m pytest -q
106 tests collected: 103 passed, 3 skipped, 0 failed (727,99 s)
```

Tiga test di-skip:

- `test_contract.py::test_gui_modules_importable` — PySide6 tidak terpasang.
- Dua test pembanding export Disco di `test_ex_11_15_bpic17.py` — file
  `exports/filter_ex1115.csv` tidak tersedia.

Tidak ada kegagalan pada modul A1, A3, A4, maupun A5 yang sudah
diimplementasikan.

## 8. Kepatuhan ruang lingkup

- Hanya 11.7 A, B, C, `filter_contains`, dan penggabung `run_11_7` yang
  diimplementasikan/diubah oleh A2.
- Tidak mengerjakan 11.7 D/E, 11.15, 11.18, 11.22, GUI, process map, atau
  algoritma discovery.
- Tidak mengubah `AnalysisResult`, `config.py`, loader, durations, atau modul
  milik anggota lain.
- Disco tidak digunakan sebagai dependensi maupun alat wajib.
- Angka acuan tidak di-hard-code di kode produksi atau script; angka acuan hanya
  ada di dokumentasi.
- Tidak ada commit, push, merge, atau PR.

## 9. Dependensi dan keterbatasan

Dependency yang dipakai A2 sudah tersedia dan diverifikasi pada eksekusi
terakhir:

| Dependency | Owner | Status | Bukti |
|---|---|---|---|
| `core.durations.mean_cycle_days` | A1 | Tersedia | Test unit + hasil B/C sama persis dengan hitungan independen. |
| `core.durations.case_durations` | A1 | Tersedia | Dipakai `mean_cycle_days`; tidak diduplikasi A2. |
| `analysis.ex_11_7_de.run_de` | A3 | Tersedia | `run_11_7` menghasilkan D/E dengan angka A3; `test_run_11_7_integrates_actual_run_de` lulus. |

Keterbatasan yang masih tercatat:

1. `load_xes` A1 hanya menerima `.xes`. Dataset `.xes.gz` dibaca lewat PM4Py
   lalu dinormalisasi ke kontrak A1 oleh script/notebook A2. Ini bukan shim
   hasil, tetapi jalur loader alternatif yang terdokumentasi. Karena itu
   `attribute_report.json` mencatat `loader` dan `order_added`.
2. `scripts/explore_lifecycle.py` milik A4 masih gagal pada dataset `.xes.gz`
   dengan `ValueError: File harus berformat XES (.xes).` Penyebabnya:
   `_load` hanya menangkap `NotImplementedError`, sedangkan `load_xes` kini
   melempar `ValueError` untuk ekstensi non-`.xes`. File tersebut tidak diubah
   karena berada di luar kepemilikan A2.
3. Unit test A4 (`tests/test_ex_11_15.py`) masih memasang test double
   `mean_cycle_days` bernilai tetap 2,5 hari. Test itu tidak memvalidasi durasi
   asli, tetapi tidak memengaruhi hasil 11.15 pada dataset. Tidak diubah karena
   di luar kepemilikan A2.
4. `run_11_18` A5 masih stub dan panel GUI masih scaffold; tidak memengaruhi
   validasi A/B/C.
5. Jupyter/nbconvert/nbclient tidak terpasang, sehingga notebook divalidasi
   lewat harness `exec`, bukan `nbconvert --execute`.
6. Branch aktif saat pekerjaan ini dilakukan adalah `feat/a2-ex117-abc`.
   Perubahan belum di-commit dan belum di-push.

## 10. Cara menjalankan analisis

Semua perintah dijalankan dari root repository dengan Python 3.12 yang memiliki
`pm4py`, `pandas`, dan `pytest`.

```powershell
# 1. Analisis A/B/C + artefak ke exports/a2_ex117_abc/ (butuh dataset)
py -3.12 scripts/analyze_a2_ex117_abc.py

# 2. Dataset lain
py -3.12 scripts/analyze_a2_ex117_abc.py --dataset "data/BPIC17.xes"

# 3. Unit test A2 (log sintetis, cepat)
py -3.12 -m pytest tests/test_ex_11_7_abc.py -q

# 4. Integration test A2 pada dataset asli
py -3.12 -m pytest tests/test_ex_11_7_abc_bpic17.py -q

# 5. Suite penuh (unit + integration)
py -3.12 -m pytest -q
```

Notebook prototipe `notebooks/a2_ex117_abc.ipynb` berisi 5 code cell dan
memerlukan dataset asli. Jalankan dari Jupyter/VS Code, atau validasi tanpa
Jupyter memakai harness `exec` seperti yang dipakai pada Bagian 7.

Pemakaian langsung dari Python:

```python
from bpic17.analysis.ex_11_7_abc import run_abc
from bpic17.analysis.ex_11_7 import run_11_7
from bpic17.core.filters_contains import filter_contains

result_a, result_b, result_c = run_abc(df)
accepted_case_ids = filter_contains(df, "O_Accepted")
all_11_7_results = run_11_7(df)  # A-C (A2) + D-E (A3)
```

`run_abc` dan `run_11_7` tidak mengubah DataFrame masukan. `run_11_7`
memerlukan `run_de` milik A3; bila modul itu tidak tersedia, import akan gagal
alih-alih memakai implementasi pengganti.
