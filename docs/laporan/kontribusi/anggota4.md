# Kontribusi Anggota 4

Peran: **Exercise 11.15, helper complete occurrence, dan dokumentasi lifecycle**.

## File yang dikerjakan

| File | Branch | Isi |
|---|---|---|
| `src/bpic17/core/filters.py` | `feat/a4-complete-helper` | `get_complete_occurrences` (sudah merge ke `main`) |
| `src/bpic17/analysis/ex_11_15.py` | `feat/a4-ex1115` | `run_11_15`: complete-only >= 2, notes pembanding, evidence |
| `tests/test_ex_11_15.py` | `feat/a4-ex1115` | 10 tes log sintetis |
| `tests/test_ex_11_15_bpic17.py` | `feat/a4-ex1115` | tes referensi XES + export Disco, skip otomatis |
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

- jumlah case dibandingkan dengan export Disco (12);
- ID case dibandingkan dua arah; selisih dicetak dan dijadikan `xfail`;
- denominator sama dengan jumlah case unik pada log;
- evidence hanya berisi lifecycle `complete`.

Hasil lokal:

```text
py -3 -m pytest tests/test_ex_11_15.py -v
10 passed

py -3 -m pytest -q
78 passed, 12 skipped
```

Skip berasal dari `PySide6` (GUI), `pm4py`/XES yang tidak tersedia, dan
`mean_cycle_days` milik A1 yang masih stub.

## Hasil validasi BPIC17

Dataset XES dan `pm4py` tidak tersedia di workspace, sehingga
`tests/test_ex_11_15_bpic17.py` di-skip. Validasi yang dapat dilakukan memakai
`exports/filter_ex1115.csv`:

- 252 event, 12 case, semuanya `lifecycle:transition = complete`;
- 25 event `W_Assess potential fraud`;
- 12 case dengan >= 2 occurrence;
- `Application_1292983087` memiliki 3 occurrence, 11 case lain memiliki 2.

Case ID acuan dari export Disco:

```text
Application_1021748617  Application_1114361455  Application_1221917431
Application_1292983087  Application_1405826636  Application_1568546217
Application_287618269   Application_412627378   Application_438711887
Application_473455481   Application_534041276   Application_612471425
```

Catatan: pembanding "semua status" sebesar 303 belum diverifikasi ulang karena
XES lengkap tidak ada. `run_11_15` menghitung angka itu dari log aktif dan
menuliskannya di `notes`. Angka 13/20 pada scaffold awal sudah diganti dengan
12/303.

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

- XES BPIC17 tidak ada di workspace; validasi angka asli dan trace lengkap
  belum dapat dijalankan.
- `pm4py` belum terpasang.
- `mean_cycle_days` dan `load_xes` milik A1 masih stub; tes memakai test double
  dan script memakai fallback.

## Review

Review `tests/test_ex_11_22.py` belum dapat dilakukan karena
`src/bpic17/analysis/ex_11_22.py` masih stub pada branch ini. Review menyusul
setelah A1 mengimplementasikan modul tersebut.
