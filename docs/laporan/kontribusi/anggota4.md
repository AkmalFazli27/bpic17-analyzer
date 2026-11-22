# Kontribusi Anggota 4

Peran: **Exercise 11.15, helper complete occurrence, dan dokumentasi lifecycle**.

## File yang dikerjakan

| File | Branch | Isi |
|---|---|---|
| `src/bpic17/core/filters.py` | `feat/a4-complete-helper` | `get_complete_occurrences` (sudah merge ke `main`) |
| `src/bpic17/analysis/ex_11_15.py` | `feat/a4-ex1115` | `run_11_15`: complete-only >= 2, notes pembanding, evidence |
| `tests/test_ex_11_15.py` | `feat/a4-ex1115` | 10 tes log sintetis |
| `tests/test_ex_11_15_bpic17.py` | `feat/a4-ex1115` | tes referensi XES, skip otomatis |
| `scripts/explore_lifecycle.py` | `feat/a4-ex1115` | eksplorasi lifecycle dan trace bukti |
| `notebooks/a4_ex1115_lifecycle.ipynb` | `feat/a4-ex1115` | prototipe dan validasi |
| `docs/lifecycle_bpic17.md` | `feat/a4-ex1115` | dokumentasi lifecycle dan bukti |
| `docs/laporan/kontribusi/anggota4.md` | `feat/a4-ex1115` | laporan ini |

## Tes yang ditulis

`tests/test_ex_11_15.py`:

- dijadwalkan 2x tetapi complete 1x → tidak lolos;
- complete 2x → lolos;
- 1 complete + 1 `ate_abort` → tidak lolos;
- 3 complete → lolos;
- satu case dihitung satu kali;
- case tanpa aktivitas target tidak muncul di hasil/evidence;
- nama aktivitas huruf kecil tetap dikenali;
- log tanpa lifecycle → `UserWarning`, catatan PERINGATAN, tidak crash;
- notes memuat perbandingan complete-only vs semua status;
- log kosong mengembalikan hasil kosong dengan kolom evidence lengkap.

`tests/test_ex_11_15_bpic17.py`:

- jumlah case dibandingkan dengan acuan complete-only 13 (PRD/Celonis);
- denominator sama dengan jumlah case unik pada log;
- evidence hanya berisi lifecycle `complete`.

Hasil lokal:

```text
py -3 -m pytest tests/test_ex_11_15.py -q
10 passed

py -3 -m pytest tests/test_ex_11_15_bpic17.py -q
3 passed

py -3 -m pytest -q -m "not slow"
91 passed, 1 skipped, 9 deselected
```

Skip berasal dari `PySide6` (GUI) yang tidak terpasang. Tes bertanda `slow`
dijalankan terpisah karena membaca XES penuh; `test_ex_11_15_bpic17.py` sudah
lulus dengan XES asli.

## Hasil validasi BPIC17

Dataset XES tersedia di `data/BPI Challenge 2017.xes` (di-gitignore) dan
`pm4py` terpasang, sehingga `tests/test_ex_11_15_bpic17.py` berjalan pada data
asli.

Hasil dari XES:

- denominator 31.509 case;
- 282 event `complete` aktivitas target di seluruh log;
- 13 case dengan >= 2 complete occurrence, total 27 event;
- `Application_1292983087` memiliki 3 occurrence, 11 case lain memiliki 2, dan
  `Application_900460993` memiliki 2;
- varian semua status: 3.282 event dan 303 case.

Pembanding "semua status" sebesar 303 sudah diverifikasi ulang pada XES
lengkap (3.282 event). `run_11_15` tetap menghitung angka itu dari log aktif
dan menuliskannya di `notes`, bukan memakai konstanta.

## Catatan implementasi

- `run_11_15` memakai `get_complete_occurrences` dari A4, lalu
  `groupby(...).size()` per case; tidak ada loop per event.
- Evidence memuat seluruh event complete pada case lolos dengan
  `role="complete"` dan `position` dari trace utuh.
- Durasi didelegasikan ke `mean_cycle_days` milik A1 dan hanya dipanggil bila
  ada case lolos.
- Tanpa kolom lifecycle, semua event aktivitas target dianggap complete dan
  hasilnya diberi PERINGATAN.
- `scripts/explore_lifecycle.py` memakai `load_xes` bila tersedia, fallback
  PM4Py selama A1 masih stub, dan tidak memuat angka acuan.

## Kendala

- `mean_cycle_days` dan `load_xes` milik A1 masih stub; tes memakai test double
  dan script memakai fallback.

## Review

`src/bpic17/analysis/ex_11_22.py` sudah terisi setelah merge `main`. Review
`run_11_22` dan `tests/test_ex_11_22.py`:

- aturan sudah level case: `O_Cancelled` harus muncul sebelum `O_Accepted`;
- satu case dihitung sekali walau ada beberapa pasangan;
- urutan memakai `(timestamp, _order)` sehingga timestamp sama tetap stabil;
- `py -3 -m pytest tests/test_ex_11_22.py -q` → 3 passed.

Tidak ditemukan masalah yang menghalangi merge.
