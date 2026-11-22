# BPIC17 Analyzer Desktop

Aplikasi desktop Python untuk mengimpor event log BPI Challenge 2017 (`.xes`)
dan menjawab Exercise 11.7 A-E, 11.15, 11.18, dan 11.22 secara dinamis, dengan
bukti case dan ekspor CSV.

## Status implementasi

Repositori ini sudah berisi implementasi analisis A1-A4. GUI dan Exercise 11.18
milik A5 masih berupa scaffold/TODO, sehingga aplikasi desktop belum menjadi
antarmuka lengkap.

| Bagian | Owner | Status | Bukti utama |
|---|---|---|---|
| Loader, durations, overview, 11.22 | A1 | Selesai | `src/bpic17/core/`, `src/bpic17/analysis/ex_11_22.py`, `tests/test_loader.py`, `tests/test_durations.py`, `tests/test_overview.py`, `tests/test_ex_11_22.py` |
| `filter_contains`, 11.7 A-C, penggabung 11.7 | A2 | Selesai dan divalidasi pada BPIC17 | `src/bpic17/core/filters_contains.py`, `src/bpic17/analysis/ex_11_7_abc.py`, `src/bpic17/analysis/ex_11_7.py`, `tests/test_ex_11_7_abc*.py`, `docs/laporan/analisis_a2_ex117_abc.md` |
| 11.7 D-E, Case Explorer, ekspor CSV | A3 | Selesai | `src/bpic17/analysis/ex_11_7_de.py`, `src/bpic17/explorer/`, `src/bpic17/export/`, `tests/test_ex_11_7_de.py`, `tests/test_exporter.py` |
| 11.15 dan helper complete occurrence | A4 | Selesai | `src/bpic17/analysis/ex_11_15.py`, `src/bpic17/core/filters.py`, `tests/test_ex_11_15*.py` |
| 11.18 dan GUI PySide6 | A5 | Belum selesai | `src/bpic17/analysis/ex_11_18.py` masih stub; panel GUI masih scaffold |

Laporan A2 yang memuat metode, angka dataset asli, dan batasan ada di
[`docs/laporan/analisis_a2_ex117_abc.md`](docs/laporan/analisis_a2_ex117_abc.md).
Kontribusi tiap anggota ada di [`docs/laporan/kontribusi/`](docs/laporan/kontribusi/).

Verifikasi terakhir (22 November 2026, dataset BPIC17 asli):

```text
py -3.12 -m pytest -q
110 tests: 107 passed, 3 skipped, 0 failed
```

Yang masih di-skip adalah test import GUI (PySide6 tidak terpasang) dan dua test
pembanding export Disco yang filenya tidak tersedia. Empat test demo backend
berjalan pada log sintetis dan tidak memerlukan dataset. Kendala yang diketahui:
`scripts/explore_lifecycle.py` (A4) belum mendukung dataset `.xes.gz`, dan
`run_11_18` milik A5 masih stub.

## Kebutuhan

- Python 3.11+ (divalidasi dengan Python 3.12.4)
- `pm4py>=2.7,<3`
- `pandas>=2.0,<4` (divalidasi dengan pandas 3.0.3)
- `pytest>=8.0,<9` untuk pengujian
- `PySide6-Essentials` hanya diperlukan untuk menjalankan GUI
- File dataset BPIC17 dari 4TU.ResearchData (tidak di-commit)

## Instalasi

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Dataset

Dataset asli yang tersedia di workspace ini:

```text
datasets/BPI Challenge 2017.xes.gz
```

Lokasi alternatif yang dikenali script dan test:

```text
data/BPI Challenge 2017.xes
data/BPI Challenge 2017.xes.gz
data/BPIC17.xes
```

Folder `datasets/`, file `data/*.xes`, `data/*.xes.gz`, dan `exports/*` diabaikan
Git. Sumber dataset dan detail versi ada di [`data/README.md`](data/README.md).

Catatan: `load_xes` A1 saat ini menerima file `.xes`. Script A2 membaca dataset
`.xes.gz` lewat PM4Py lalu menormalkan DataFrame ke kontrak A1; modul produksi
tetap memakai kontrak yang sama.

## Menjalankan analisis

GUI (masih scaffold, memerlukan PySide6):

```powershell
python main.py
```

Analisis 11.7 A-C dan artefak validasi A2:

```powershell
py -3.12 scripts/analyze_a2_ex117_abc.py
```

Script menulis case ID, evidence, ringkasan, dan laporan atribut ke
`exports/a2_ex117_abc/` (diabaikan Git).

Eksplorasi lifecycle 11.15 (A4):

```powershell
py -3.12 scripts/explore_lifecycle.py
```

Demo progress backend A1-A4 (satu perintah):

```powershell
py -3.12 scripts/demo_backend.py --dataset "datasets/BPI Challenge 2017.xes.gz"
```

Script menampilkan overview, 11.7 A-E, 11.15, 11.22, bukti case, dan menulis CSV
ke `exports/demo/`. Panduan pembagian demo per anggota ada di
[`docs/demo_progress.md`](docs/demo_progress.md).

Notebook prototipe ada di `notebooks/` dan bukan syarat menjalankan aplikasi.

## Menjalankan test

```powershell
# seluruh test, termasuk test dataset BPIC17 bertanda slow
py -3.12 -m pytest -q

# test cepat tanpa dataset penuh
py -3.12 -m pytest -q -m "not slow"

# integration test dataset BPIC17
py -3.12 -m pytest -q -m slow
```

Test dataset akan dilewati otomatis bila file BPIC17 tidak tersedia. Test GUI
dilewati bila PySide6 belum terpasang. Penjelasan organisasi test ada di
[`tests/README.md`](tests/README.md).

## Struktur folder

```text
src/bpic17/
  config.py, models.py       kontrak kolom dan AnalysisResult
  core/                      loader, overview, durations, filter contains/endpoint/complete
  analysis/                  ex_11_7_abc, ex_11_7_de, ex_11_7, ex_11_15, ex_11_18, ex_11_22
  explorer/                  detail case, pencarian, membership
  export/                    ekspor CSV ringkasan dan case
  gui/                       scaffold PySide6 (A5)
tests/                       unit test sintetis + integration test dataset BPIC17
scripts/                     script analisis/validasi, terpisah dari source utama
notebooks/                   prototipe per anggota
docs/                        planning, laporan, kontribusi, referensi, screenshot
data/                        dokumentasi dataset dan log sintetis
datasets/                    dataset asli (diabaikan Git)
exports/                     artefak keluaran (diabaikan Git)
main.py                      entry point GUI
```

## Tim dan pembagian kerja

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
