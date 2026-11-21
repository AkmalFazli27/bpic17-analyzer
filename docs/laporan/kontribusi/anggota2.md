# Kontribusi Anggota 2

## File yang dikerjakan

- `src/bpic17/core/filters_contains.py` — implementasi `filter_contains`.
- `src/bpic17/analysis/ex_11_7_abc.py` — implementasi `run_abc` untuk 11.7 A, B, dan C.
- `src/bpic17/analysis/ex_11_7.py` — penggabung `run_11_7` (A2 + A3) tanpa duplikasi logika.
- `tests/test_ex_11_7_abc.py` — unit test sintetis untuk filter, A/B/C, dan penggabung.
- `tests/test_ex_11_7_abc_bpic17.py` — validasi otomatis pada dataset BPIC17 asli.
- `scripts/analyze_a2_ex117_abc.py` — script analisis/validasi PM4Py + Pandas, termasuk penyimpanan Case ID dan evidence.
- `notebooks/a2_ex117_abc.ipynb` — prototipe/validasi PM4Py (bukan pengganti modul produksi).
- `docs/laporan/analisis_a2_ex117_abc.md` — laporan analisis, pemeriksaan atribut, hasil, dan perbandingan dengan acuan.
- `docs/laporan/kontribusi/anggota2.md` — dokumen ini.
- `.gitignore` — menambahkan `datasets/` agar file XES tidak ikut ter-`git add`.

Tidak ada perubahan pada `AnalysisResult`, `config.py`, loader, durations, modul D/E, GUI, atau file milik anggota lain.

Analisis memakai **Python + PM4Py + Pandas** dan dapat dijalankan dari terminal VS Code. **Disco tidak digunakan** sebagai dependensi maupun alat wajib. Tidak ada process map atau algoritma discovery yang dijalankan.

## Implementasi

### `filter_contains(df, activity)`

- Mengembalikan Case ID unik yang memiliki minimal satu event dengan nama aktivitas yang cocok.
- Nama aktivitas pada log dan parameter di-strip sebelum dibandingkan secara tepat (case-sensitive).
- Case ID dikembalikan sesuai urutan kemunculan pertama.
- DataFrame asli tidak diubah dan tidak ada event yang dihapus.
- Log kosong mengembalikan `[]`.

### `run_abc(df)`

Menghasilkan `list[AnalysisResult]` berurutan `[11.7-A, 11.7-B, 11.7-C]`.

- **11.7 A** — jumlah Case ID unik; denominator sama dengan jumlah case; persentase 100% untuk log tidak kosong.
- **11.7 B** — mean cycle time seluruh case dalam hari melalui `core.durations.mean_cycle_days`.
- **11.7 C** — case yang memuat minimal satu `O_Accepted`; jumlah case dihitung unik; cycle time memakai seluruh event dalam case; evidence berisi semua event `O_Accepted` pada case terpilih dengan `role="trigger"` dan posisi 0-based pada trace utuh.
- Log kosong menghasilkan `percentage=None`, `mean_cycle_days=None`, `case_ids=[]`, dan evidence kosong dengan kolom baku.
- `rule`, `denominator`, `case_ids`, `evidence`, `notes`, dan `details` diisi sesuai kontrak proyek.

## Tes yang ditulis

`tests/test_ex_11_7_abc.py` memuat 23 test:

- filter menghitung case sekali;
- filter men-strip whitespace aktivitas;
- filter mengembalikan kosong untuk aktivitas tidak dikenal dan log kosong;
- filter tidak mengubah DataFrame;
- jumlah case unik 11.7 A;
- mean cycle time seluruh case 11.7 B;
- case `O_Accepted` 11.7 C;
- beberapa `O_Accepted` dalam satu case dihitung sekali;
- tidak ada `O_Accepted`;
- log kosong;
- case tunggal dan case satu event;
- cycle time 11.7 C memakai seluruh trace;
- evidence `O_Accepted` memiliki `role="trigger"` dan posisi trace utuh;
- evidence tetap terbentuk saat kolom opsional lifecycle/resource tidak ada;
- evidence tetap terbentuk saat kolom `_order` tidak ada;
- denominator 11.7 C memakai seluruh case;
- `run_abc` tidak mengubah DataFrame;
- `run_abc` benar-benar memanggil `mean_cycle_days` dengan DataFrame penuh dan case ID yang tepat;
- catatan 11.7 C menjelaskan aturan hitung sekali dan trace utuh;
- `run_11_7` memanggil `run_abc` lalu `run_de` tanpa menduplikasi logika;
- test integrasi helper A1 yang otomatis berjalan setelah `mean_cycle_days` tersedia.

`tests/test_ex_11_7_abc_bpic17.py` memuat 5 test validasi dataset asli yang
tidak memuat angka acuan dan ditandai `slow`:

- kolom wajib lengkap dan tidak ada timestamp tidak valid;
- A menghitung setiap Case ID unik tepat sekali;
- B sama dengan API independen PM4Py `get_all_case_durations` (toleransi `1e-9`);
- C konsisten dengan `filter_contains` dan memakai trace utuh;
- evidence C mencakup semua case terpilih dengan `position` trace utuh.

## Hasil pengujian

Perintah dan hasil yang benar-benar dijalankan:

```text
py -3.12 -m pytest tests/test_ex_11_7_abc.py -v
22 passed, 1 skipped

py -3.12 -m pytest tests/test_ex_11_7_abc_bpic17.py -v
5 passed

py -3.12 -m pytest -m "not slow" -q
27 passed, 2 skipped, 5 deselected
```

Test yang di-skip adalah `test_real_mean_cycle_days_available_when_a1_ready` karena `src/bpic17/core/durations.py` masih berupa stub A1, serta test GUI karena PySide6 belum terpasang.

```text
py -3.12 -m compileall -q src tests scripts
OK
```

Lima test dataset asli dilewati otomatis bila file XES tidak tersedia; dengan
dataset yang ada di environment ini seluruhnya lulus.

## Validasi BPIC17

Dataset yang tersedia di environment ini:

```text
datasets/BPI Challenge 2017.xes.gz
29.658.747 byte
```

Validasi dijalankan dengan `scripts/analyze_a2_ex117_abc.py` (fallback PM4Py karena `core.loader.load_xes` masih stub A1) dan dengan `tests/test_ex_11_7_abc_bpic17.py` yang memeriksa hasil terhadap API durasi PM4Py sendiri. Script membaca langsung XES.gz dan menghasilkan:

```text
events : 1.202.267
cases  : 31.509
NaT    : 0
```

Hasil validasi (jumlah case, case ID, dan evidence dari kode produksi A2; durasi dari shim sementara pengganti helper A1):

| Butir | Hasil |
|---|---|
| 11.7 A | 31.509 case |
| 11.7 B | 21,899605591087365 hari |
| 11.7 C | 17.228 case (54,67644165159161%) |
| 11.7 C mean | 18,134256890657383 hari |
| `filter_contains` `O_Accepted` | 17.228 case |
| Evidence 11.7 C | 17.228 baris |

Hasil tersebut sesuai acuan PRD: A = 31.509; B ≈ 21,9 hari; C = 17.228 case dengan ≈ 18,1 hari.

**Catatan metodologi:** `core.durations.mean_cycle_days` masih stub A1, sehingga validasi durasi memakai shim lokal sementara yang mengikuti kontrak A1 (`max(timestamp) - min(timestamp)` per case, dibagi 86.400 detik). Shim hanya dipakai di script validasi dan tidak ditambahkan ke kode produksi. Kode produksi `ex_11_7_abc` tetap memanggil helper A1; setelah helper tersedia, tidak perlu perubahan pada modul A2.

Jalur load notebook juga diverifikasi dengan pm4py 2.7.23.13: `pm4py.read_xes` + `pm4py.convert_to_dataframe` pada dataset yang sama menghasilkan 1.202.267 event, 31.509 case, dan 17.228 event `O_Accepted`. `run_abc` pada DataFrame hasil pm4py dengan shim durasi menghasilkan angka yang sama (A = 31.509; B = 21,899605591087365 hari; C = 17.228 case dengan 18,134256890657383 hari). Notebook tidak dieksekusi lewat Jupyter karena Jupyter tidak terpasang; sel-sel load dijalankan sebagai script validasi.

## Kendala dan dependensi

1. **`mean_cycle_days` A1 belum tersedia.** `run_abc` pada log tidak kosong akan memanggil helper tersebut dan saat ini masih menerima `NotImplementedError`. Unit test A2 memakai test double untuk mengisolasi dependensi ini; satu test integrasi akan berjalan otomatis setelah A1 selesai.
2. **`load_xes` A1 belum tersedia.** Validasi dataset memakai fallback PM4Py di `scripts/analyze_a2_ex117_abc.py`. Loader produksi tetap menjadi tanggung jawab A1.
3. **`run_de` A3 belum tersedia.** Penggabung `run_11_7` sudah diimplementasikan sebagai `run_abc(df) + run_de(df)`; ia baru mengembalikan lima butir setelah `run_de` tersedia, dan test A2 memakai stub untuk memverifikasi urutan pemanggilan.
4. **Disco belum dijalankan.** Latihan manual Disco membutuhkan aplikasi Disco dan screenshot; dokumen `docs/disco/disco_a2_ex117_abc.md` masih berstatus checklist. Tidak ada angka Disco yang dikarang.
5. **Branch aktif.** Saat audit awal branch aktif adalah `main`; pada akhir pekerjaan HEAD berada di branch `anggota2` (perubahan checkout tercatat di reflog, bukan dilakukan oleh proses ini). Belum ada commit, push, merge, atau PR. Sebelum commit, pastikan perubahan berada di branch yang disepakati, misalnya `feat/a2-ex117-abc` sesuai `CONTRIBUTING.md`.

## Review

- Signature `filter_contains(df, activity)`, `run_abc(df)`, dan `run_11_7(df)` tidak berubah dari kontrak.
- `AnalysisResult` dan skema evidence tidak diubah.
- `filter_contains` tetap dapat diimpor ulang oleh `core.filters` (A4) dan dipakai A3.
- Tidak ada file milik anggota lain yang diubah; `run_11_7` berada di file A2 sesuai README dan plan.
- Dataset tidak dipindahkan, diubah, atau dihapus; `datasets/` ditambahkan ke `.gitignore`.
- Tidak ada commit, push, merge, atau PR.
