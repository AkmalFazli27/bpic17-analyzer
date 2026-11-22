# Indeks Kontribusi Anggota

Dokumen ini merangkum kontribusi berdasarkan file, test, dan riwayat Git yang
ada di repositori. Dokumen rinci per anggota tetap menjadi sumber utama.

| Anggota | Fokus aktual | File utama | Test | Status |
|---|---|---|---|---|
| A1 | Loader, durations, overview, 11.22 | `src/bpic17/core/loader.py`, `durations.py`, `overview.py`, `src/bpic17/analysis/ex_11_22.py` | `tests/test_loader.py`, `test_durations.py`, `test_overview.py`, `test_ex_11_22.py` | Selesai |
| A2 | `filter_contains`, 11.7 A-C, penggabung 11.7 | `src/bpic17/core/filters_contains.py`, `src/bpic17/analysis/ex_11_7_abc.py`, `ex_11_7.py` | `tests/test_ex_11_7_abc.py` (27), `test_ex_11_7_abc_bpic17.py` (6) | Selesai dan divalidasi BPIC17 |
| A3 | `filter_endpoint`, 11.7 D-E, explorer, ekspor | `src/bpic17/core/filters_endpoint.py`, `src/bpic17/analysis/ex_11_7_de.py`, `src/bpic17/explorer/`, `src/bpic17/export/` | `tests/test_ex_11_7_de.py`, `test_exporter.py` | Selesai |
| A4 | Complete occurrence, 11.15, lifecycle | `src/bpic17/core/filters.py`, `src/bpic17/analysis/ex_11_15.py`, `scripts/explore_lifecycle.py` | `tests/test_ex_11_15.py`, `test_ex_11_15_bpic17.py` | Selesai untuk analisis; script lifecycle belum mendukung `.xes.gz` |
| A5 | 11.18 dan GUI | `src/bpic17/analysis/ex_11_18.py`, `src/bpic17/gui/` | `tests/test_contract.py` (import GUI) | Belum selesai; `run_11_18` masih stub dan panel GUI masih scaffold |

## Status verifikasi terakhir

Tanggal: 22 November 2026, branch `feat/a2-ex117-abc`, Python 3.12.4,
pandas 3.0.3, PM4Py 2.7.23.13, pytest 8.4.2.

```text
py -3.12 -m pytest -q
106 tests: 103 passed, 3 skipped, 0 failed (727,99 s)

py -3.12 -m pytest -q -m "not slow"
95 passed, 1 skipped, 10 deselected

py -3.12 -m pytest -q -m slow
8 passed, 2 skipped
```

Tiga test yang di-skip:

- `test_contract.py::test_gui_modules_importable` — PySide6 tidak terpasang.
- Dua test pembanding export Disco di `test_ex_11_15_bpic17.py` — file
  `exports/filter_ex1115.csv` tidak tersedia. Kedua test ini menghabiskan
  waktu baca dataset sebelum di-skip.

## Catatan audit

- Dokumen `anggota1.md`, `anggota3.md`, dan `anggota4.md` masih memuat catatan
  historis saat `mean_cycle_days`/`load_xes` A1 belum tersedia. Implementasi A1
  saat ini sudah ada dan dipakai oleh modul A2/A3/A4.
- Dokumen `anggota5.md` masih TODO karena pekerjaan A5 belum diimplementasikan.
- Laporan A2 yang memuat hasil eksekusi terbaru ada di
  `docs/laporan/analisis_a2_ex117_abc.md`.
- Kontribusi tidak diklaim berdasarkan asumsi; status di atas mengikuti file
  dan test yang benar-benar ada.
- `scripts/explore_lifecycle.py` (A4) gagal pada dataset `.xes.gz` dengan
  `ValueError: File harus berformat XES (.xes).` karena `_load` hanya menangkap
  `NotImplementedError`. Perbaikan berada di ranah A1/A4.
- `tests/test_ex_11_15.py` (A4) masih memakai test double `mean_cycle_days`
  bernilai tetap; hasil durasi 11.15 tidak diuji dengan helper A1 asli.
