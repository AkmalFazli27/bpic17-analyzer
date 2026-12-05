# Process Miner

Aplikasi desktop PySide6 dan PM4Py untuk mengimpor event log XES, memeriksa
atribut, memfilter case atau event, serta menjalankan Exercise 11.7 A-E,
11.15, 11.18, dan 11.22 dengan bukti case dan ekspor CSV.

## Instalasi Windows

1. Instal Python 3.14 x64, lalu buka PowerShell dan periksa `py -3.14 --version`.
   Unduh dari [Python untuk Windows](https://www.python.org/downloads/windows/).
2. Buka folder yang berisi `main.py` dan jalankan perintah berikut. Versi dependensi
   langsung tercantum di [`requirements.txt`](requirements.txt).

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

3. Untuk render Petri net, unduh installer x64 dari [Graphviz](https://graphviz.org/download/#windows).
   Pilih opsi menambahkan Graphviz ke `PATH`. Jika opsi itu terlewat, tambahkan
   folder `bin` instalasi Graphviz ke `Path` pengguna melalui pengaturan Environment Variables.
   Buka PowerShell baru dan periksa `dot -V`.

## Impor dan pemetaan kolom (F08)

1. Buka **Dataset → Impor Dataset…** dan pilih `.xes` atau `.xes.gz`.
2. Periksa jumlah case, event, aktivitas, atribut, rentang waktu, dan pemetaan kolom.
   Aplikasi mendeteksi `case:concept:name`, `concept:name`, dan `time:timestamp`
   sebagai kunci standar. Untuk log dengan kunci berbeda, pilih kolom sumber
   pada dialog yang muncul. Kolom trace tampil dengan prefiks `case:`.
3. Gunakan **Koreksi Pemetaan Kolom…** untuk mengubah pemetaan log aktif.
   Penerapan yang berhasil membaca ulang file sumber dan mereset filter serta
   hasil analisis. Jika impor atau validasi gagal, banner menjelaskan penyebabnya
   dan dataset sebelumnya tetap aktif. Tombol **Detail** membuka informasi teknis.
4. Gunakan **Filter** untuk menentukan log aktif. Pilihan aktivitas pada Exercise
   berasal dari log yang dimuat. Saat aktivitas bawaan studi kasus tersedia,
   pilihan awal mengikuti Exercise BPIC17.

Untuk pengujian, unduh [Sepsis Cases - Event Log dari 4TU.ResearchData](https://doi.org/10.4121/uuid:915d2bfb-7e84-49ad-a286-dc35f063a460)
dan [BPI Challenge 2017](data/README.md). Berkas dapat disimpan di `datasets/`
atau di `data/` dengan ekstensi `.xes` atau `.xes.gz`. Lokasi BPIC17 yang dikenali
tes regresi antara lain berikut ini.

```text
data/BPI Challenge 2017.xes
data/BPI Challenge 2017.xes.gz
data/BPIC17.xes
datasets/BPI Challenge 2017.xes.gz
```

### Kontrak log untuk modul analisis

`core.log_schema.ColumnMapping` menyimpan nama kolom sumber. Loader menyediakan
kolom standar untuk analisis dan filter, menyimpan pilihan sumber di
`df.attrs["column_mapping"]`, dan mengurutkan event berdasarkan case, timestamp
UTC, serta urutan asal saat timestamp sama. `load_xes(path)` memakai kunci XES
standar dan `load_mapped_xes(path, mapping)` menerima pemetaan sumber khusus.
Untuk frame hasil impor, gunakan
kolom standar sebagai input preprocessing dan sertakan pilihan sumber untuk
membedakan konfigurasi pemetaan dalam metadata eksekusi.

## Skrip pendukung Tahap 1

Analisis 11.7 A-C dan artefak validasi A2:

```powershell
.\.venv\Scripts\python.exe scripts/analyze_a2_ex117_abc.py
```

Script menulis case ID, evidence, ringkasan, dan laporan atribut ke
`exports/a2_ex117_abc/` (diabaikan Git).

Eksplorasi lifecycle 11.15 (A4):

```powershell
.\.venv\Scripts\python.exe scripts/explore_lifecycle.py
```

Demo progress backend A1-A4 (satu perintah):

```powershell
.\.venv\Scripts\python.exe scripts/demo_backend.py --dataset "data/BPIC17.xes"
```

Script menampilkan overview, 11.7 A-E, 11.15, 11.22, bukti case, dan menulis CSV
ke `exports/demo/`. Panduan pembagian demo per anggota ada di
[`docs/demo_progress.md`](docs/demo_progress.md).

Notebook prototipe ada di `notebooks/` dan bukan syarat menjalankan aplikasi.

## Menjalankan test

```powershell
# seluruh test, termasuk test dataset BPIC17 bertanda slow
.\.venv\Scripts\python.exe -m pytest -q

# test cepat tanpa dataset penuh
.\.venv\Scripts\python.exe -m pytest -q -m "not slow"

# integration test dataset BPIC17
.\.venv\Scripts\python.exe -m pytest -q -m slow
```

Tes dataset dilewati bila file BPIC17 belum tersedia. Tes render yang memakai
Graphviz dilewati bila `dot` belum ada di `PATH`. Penjelasan organisasi tes ada di
[`tests/README.md`](tests/README.md).

## Struktur folder

```text
src/bpic17/
  config.py, models.py       kontrak kolom dan AnalysisResult
  core/                      pemetaan kolom, loader, overview, durations dan filter
  analysis/                  ex_11_7_abc, ex_11_7_de, ex_11_7, ex_11_15, ex_11_18, ex_11_22
  explorer/                  detail case, pencarian, membership
  export/                    ekspor CSV ringkasan dan case
  gui/                       aplikasi desktop PySide6
tests/                       unit test sintetis + integration test dataset BPIC17
scripts/                     script analisis/validasi, terpisah dari source utama
notebooks/                   prototipe per anggota
docs/                        planning, laporan, kontribusi, referensi, screenshot
data/                        dokumentasi dataset dan log sintetis
datasets/                    dataset asli (diabaikan Git)
exports/                     artefak keluaran (diabaikan Git)
main.py                      entry point GUI
```

## Tim dan pembagian kerja Tahap 1

| Anggota | Fokus | Branch | Dokumen |
|---|---|---|---|
| A1 | Core, loader, durations, overview, 11.22 | `feat/a1-core` | `docs/laporan/kontribusi/anggota1.md` |
| A2 | `filter_contains`, 11.7 A-C, penggabung 11.7 | `feat/a2-ex117-abc` | `docs/laporan/kontribusi/anggota2.md` |
| A3 | `filter_endpoint`, 11.7 D-E, Case Explorer, ekspor | `feat/a3-ex117-de-explorer` | `docs/laporan/kontribusi/anggota3.md` |
| A4 | `get_complete_occurrences`, 11.15, lifecycle | `feat/a4-ex1115` | `docs/laporan/kontribusi/anggota4.md` |
| A5 | 11.18, GUI PySide6, workers, integrasi, QA | `feat/a5-gui-ex1118` | `docs/laporan/kontribusi/anggota5.md` |

## Aturan penting

- Semua jawaban dihitung dari log yang dipilih pengguna; tidak ada angka hard-coded.
- Semua agregat level case, bukan level event.
- Cycle time dari trace utuh untuk case terpilih.
- Urutan event: `(case:concept:name, time:timestamp, _order)`.
- Lifecycle complete-only untuk 11.15/11.18.
- Resource kosong tidak dianggap satu resource yang sama.
- Satu file satu owner; lihat [`CONTRIBUTING.md`](CONTRIBUTING.md).
