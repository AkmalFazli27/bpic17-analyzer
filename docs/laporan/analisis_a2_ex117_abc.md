# Analisis Exercise 11.7 A, B, C — Anggota 2

Dokumen ini mencatat proses analisis, hasil, dan perbandingan terhadap angka acuan
untuk Exercise 11.7 A, B, dan C. Analisis dilakukan dengan **Python + PM4Py +
Pandas** dan dapat dijalankan dari terminal VS Code. **Disco tidak digunakan**
sebagai dependensi maupun alat wajib.

Ruang lingkup dokumen ini hanya 11.7 A, B, C dan `filter_contains`. Analisis
11.7 D/E, 11.15, 11.18, 11.22, GUI, process map, dan algoritma discovery tidak
dikerjakan di sini.

## 1. Environment dan dataset

| Item | Nilai |
|---|---|
| Python | 3.12.4 |
| pandas | 3.0.3 |
| PM4Py | 2.7.23.13 |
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

Script mencoba `bpic17.core.loader.load_xes` milik Anggota 1 terlebih dahulu.
Karena loader tersebut masih stub, script melakukan fallback ke
`pm4py.read_xes` + `pm4py.convert_to_dataframe`, lalu menerapkan kontrak
DataFrame A1. Setelah loader A1 tersedia, script otomatis memakai loader
tersebut tanpa perubahan alur analisis.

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
2. `_order` ditambahkan dari urutan baris asli karena DataFrame hasil PM4Py
   belum memilikinya.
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
- Perhitungan memanggil `core.durations.mean_cycle_days` milik A1. Karena helper
  tersebut masih stub, script validasi memasang shim sementara yang mengikuti
  kontrak A1; kode produksi tidak menyalin logika durasi.

### 11.7 C — case dengan `O_Accepted`

- Pilih Case ID unik yang memiliki minimal satu event `O_Accepted`.
- Case dengan beberapa `O_Accepted` tetap dihitung satu kali.
- Cycle time memakai **seluruh trace** case, bukan hanya event `O_Accepted`.
- Denominator adalah seluruh case pada log aktif.
- Evidence memuat semua event `O_Accepted` pada case terpilih, dengan
  `role="trigger"` dan `position` 0-based pada trace utuh.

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

**Catatan penting:** hasil B dan C di atas masih memakai shim durasi sementara
karena `mean_cycle_days` A1 belum tersedia. Setelah A1 mengimplementasikan
helper tersebut, jalankan ulang script dan perbarui tabel ini bila hasil
berubah. Perbedaan yang muncul harus dicatat, bukan dihilangkan dengan
mengubah angka di kode.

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

## 7. Validasi unit test

Perintah yang dijalankan:

```text
py -3.12 -m pytest tests/test_ex_11_7_abc.py -v
22 passed, 1 skipped

py -3.12 -m pytest tests/test_ex_11_7_abc_bpic17.py -v
5 passed

py -3.12 -m pytest -m "not slow" -q
27 passed, 2 skipped, 5 deselected

py -3.12 -m compileall -q src tests scripts
OK
```

Test A2 memakai log sintetis dan tidak memakai angka acuan BPIC17. Satu test
integrasi di-skip karena `mean_cycle_days` A1 masih stub; test GUI di-skip
karena PySide6 belum terpasang. Test mencakup antara lain:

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
- `run_11_7` memanggil `run_abc` lalu `run_de` tanpa menduplikasi logika.

### Validasi dataset asli (otomatis)

`tests/test_ex_11_7_abc_bpic17.py` membaca XES asli dan memeriksa hasil A/B/C
tanpa memuat angka acuan sama sekali. Semua ekspektasi dihitung dari dataset
yang sedang dibaca:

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

Test ditandai `slow` dan dilewati otomatis bila file dataset tidak ada. Jalankan
dengan `py -3.12 -m pytest tests/test_ex_11_7_abc_bpic17.py -v`.

## 8. Kepatuhan ruang lingkup

- Hanya 11.7 A, B, C dan `filter_contains` yang diimplementasikan.
- Tidak mengerjakan 11.7 D/E, 11.15, 11.18, 11.22, GUI, process map, atau
  algoritma discovery.
- Tidak mengubah `AnalysisResult`, `config.py`, loader, durations, atau modul
  milik anggota lain.
- Disco tidak digunakan sebagai dependensi maupun alat wajib.
- Angka acuan tidak di-hard-code di kode produksi atau script; angka acuan hanya
  ada di dokumentasi.
- Tidak ada commit, push, merge, atau PR.

## 9. Dependensi yang masih terbuka

1. `mean_cycle_days` dan `case_durations` A1 masih stub. Script dan test
   validasi memakai shim sementara; `run_abc` produksi tetap memanggil helper
   A1.
2. `load_xes` A1 masih stub. Script memakai fallback PM4Py yang mengikuti
   kontrak A1.
3. `run_de` A3 masih stub. Penggabung `run_11_7` sudah diimplementasikan sebagai
   `run_abc(df) + run_de(df)` tanpa menduplikasi logika, dan baru menghasilkan
   lima butir setelah `run_de` tersedia.
4. Branch aktif saat pekerjaan ini dilakukan adalah `anggota2`, bukan
   `feat/a2-ex117-abc`. Perubahan belum di-commit.
5. Folder `datasets/` ditambahkan ke `.gitignore` agar file XES 29 MB tidak ikut
   ter-`git add`.
