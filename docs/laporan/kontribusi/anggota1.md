# Kontribusi Anggota 1

## File yang dikerjakan

- `src/bpic17/core/loader.py`: impor XES, validasi log, urutan event stabil.
- `src/bpic17/core/durations.py`: durasi case dan mean cycle time.
- `src/bpic17/core/overview.py`: statistik ringkas log aktif.
- `src/bpic17/analysis/ex_11_22.py`: analisis eventually follows level case.
- `docs/definisi_filter.md` dan `data/README.md`.

## Tes yang ditulis

- `tests/test_loader.py`
- `tests/test_durations.py`
- `tests/test_overview.py`
- `tests/test_ex_11_22.py`

## Hasil validasi BPIC17

Menunggu file `data/BPIC17.xes` tersedia di mesin pengujian.

## Kendala

Dataset BPIC17 dan dependensi proyek harus tersedia sebelum validasi penuh.

## Review

Perlu review integrasi GUI setelah seluruh modul analisis digabungkan.
