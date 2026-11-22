# Organisasi Test

Test dibagi berdasarkan kebutuhan data:

## Unit test (log sintetis)

Menggunakan `tests/helpers.make_log` dan tidak membutuhkan dataset BPIC17.
Contoh:

- `test_loader.py`, `test_durations.py`, `test_overview.py`
- `test_ex_11_7_abc.py`, `test_ex_11_7_de.py`, `test_ex_11_15.py`
- `test_ex_11_22.py`, `test_exporter.py`, `test_contract.py`

## Integration test dataset BPIC17

Membaca file XES asli dan diberi penanda `slow`:

- `test_ex_11_7_abc_bpic17.py` (A2)
- `test_ex_11_15_bpic17.py` (A4)

Test ini otomatis dilewati bila dataset tidak tersedia. Letakkan dataset di
`datasets/BPI Challenge 2017.xes.gz` atau salah satu lokasi alternatif yang
tercantum di `data/README.md`.

## Perintah

```powershell
# semua test
py -3.12 -m pytest -q

# hanya unit test cepat
py -3.12 -m pytest -q -m "not slow"

# hanya integration test dataset
py -3.12 -m pytest -q -m slow
```

Test tidak boleh bergantung pada mock/shim sementara untuk dependency yang
sudah tersedia. Mock hanya dipakai untuk memverifikasi pemanggilan/delegasi
fungsi, bukan untuk menggantikan hasil analisis.

## Status terakhir (22 November 2026)

```text
py -3.12 -m pytest -q               -> 110 collected, 107 passed, 3 skipped
py -3.12 -m pytest -q -m "not slow" -> 99 passed, 1 skipped, 10 deselected
py -3.12 -m pytest -q -m slow       -> 8 passed, 2 skipped
```

Skip: satu test import GUI (PySide6 tidak terpasang) dan dua test pembanding
export Disco A4 (`exports/filter_ex1115.csv` tidak tersedia). Empat test
`test_demo_backend.py` berjalan pada log sintetis dan tidak memerlukan dataset.

Penyimpangan yang diketahui dan sengaja tidak diubah oleh A2:

- `test_ex_11_15.py` dan `test_ex_11_15_bpic17.py` (A4) masih memasang test
  double `mean_cycle_days`, sehingga durasi 11.15 tidak diuji dengan helper A1
  asli.
- `scripts/explore_lifecycle.py` (A4) belum menangani dataset `.xes.gz`.
- `run_11_18` (A5) masih stub; belum ada `test_ex_11_18.py`.
