# Kontribusi Anggota 3

Peran: **Exercise 11.7 D–E + Case Explorer + Ekspor CSV** (bobot 22%).

## File yang dikerjakan

| File | Branch | Isi |
|---|---|---|
| `src/bpic17/core/filters_endpoint.py` | `feat/a3-endpoint-filter` | `filter_endpoint` berbasis event terakhir |
| `tests/test_ex_11_7_de.py` | `feat/a3-endpoint-filter` + `feat/a3-ex117-de` | Test endpoint dan 11.7 D/E |
| `src/bpic17/analysis/ex_11_7_de.py` | `feat/a3-ex117-de` | `run_de` untuk D dan E |
| `src/bpic17/explorer/case_detail.py` | `feat/a3-case-explorer` | `get_case_events`, `search_cases`, `case_memberships` |
| `tests/test_exporter.py` | `feat/a3-case-explorer` + `feat/a3-export-csv` | Test Case Explorer dan exporter |
| `src/bpic17/export/exporter.py` | `feat/a3-export-csv` | CSV ringkasan dan daftar case |
| `docs/laporan/kontribusi/anggota3.md` | `docs/a3-validation-contribution` | Laporan ini |

## Tes yang ditulis

- `tests/test_ex_11_7_de.py`
  - endpoint memilih event terakhir;
  - tie timestamp memakai `_order`;
  - activity case-insensitive dan spasi dirapikan;
  - log kosong, activity tidak ditemukan, input tidak berubah;
  - D dan E tidak dipaksa saling eksklusif;
  - `O_Cancelled` di tengah trace tidak dihitung canceled;
  - mean cycle time memakai trace utuh;
  - evidence D memuat semua `O_Refused`;
  - evidence E hanya event terakhir `O_Cancelled`;
  - denominator, persentase, log kosong, kolom opsional hilang.
- `tests/test_exporter.py`
  - event case terurut dan memakai `_order` saat timestamp sama;
  - pencarian case ID case-insensitive;
  - membership case ke kode analisis;
  - CSV summary dan cases round-trip;
  - CSV dengan evidence dan tanpa evidence;
  - encoding `utf-8-sig` (BOM);
  - daftar case kosong tetap menulis header.

Hasil lokal pada branch `docs/a3-validation-contribution`:

```text
python -m pytest tests/test_ex_11_7_de.py -v
21 passed, 1 skipped

python -m pytest tests/test_exporter.py -v
19 passed

python -m pytest -q
46 passed, 7 skipped
```

Skip berasal dari `PySide6`, `pm4py`, dan `mean_cycle_days` milik A1 yang
belum tersedia. Setelah seluruh branch digabung di `feat/a3-integration`,
suite penuh menghasilkan **68 passed, 8 skipped**.

## Hasil validasi BPIC17

**Belum dapat dijalankan pada dataset asli.** Kondisi workspace:

- `data/BPIC17.xes` tidak tersedia;
- `pm4py` belum terpasang;
- `mean_cycle_days` milik A1 masih `NotImplementedError`.

Karena itu, angka berikut adalah **acuan materi**, bukan hasil pengukuran
lokal:

| Butir | Jumlah case | Rata-rata cycle time |
|---|---:|---:|
| 11.7 D — memuat `O_Refused` | 3.720 | ≈ 16,8 hari |
| 11.7 E — event terakhir `O_Cancelled` | 4.436 | ≈ 23 hari |

Rencana validasi setelah dependency tersedia:

```powershell
python -m pytest tests/test_ex_11_7_de.py tests/test_exporter.py -v
python -c "import sys; sys.path.insert(0, 'src'); from bpic17.core.loader import load_xes; from bpic17.analysis.ex_11_7_de import run_de; df, info = load_xes('data/BPIC17.xes'); [print(r.code, r.n_cases, r.mean_cycle_days) for r in run_de(df)]"
```

Yang harus dicatat dari hasil asli:

- jumlah case dan mean cycle time D/E;
- contoh case yang punya `O_Refused` dan `O_Accepted` (lolos C dan D);
- contoh case yang punya `O_Cancelled` di tengah tetapi tidak lolos E;
- screenshot Case Explorer dan CSV untuk bukti.

## Catatan implementasi

- **D** memakai `filter_contains` dari A2; case dihitung sekali walau
  `O_Refused` muncul berkali-kali.
- **E** memakai `filter_endpoint`; `O_Cancelled` di tengah trace tidak
  dianggap canceled.
- C dan D tidak dipaksa saling eksklusif.
- Cycle time selalu dihitung dari trace utuh, bukan dari event yang sudah
  difilter.
- CSV memakai `utf-8-sig` agar terbuka benar di Excel.
- CSV summary memuat aturan, jumlah case, denominator, persentase, mean, dan
  notes. CSV cases memuat `case_id`, `code`, `rule`, `n_cases`, dan
  `denominator`; evidence opsional digabung berdasarkan `case_id`.
- Case Explorer menampilkan `lifecycle` dan `resource` jika kolomnya tersedia.

## Reset dan re-run

Semua fungsi analisis A3 bersifat murni dan tidak menyimpan state:
`filter_endpoint(df, ...)`, `run_de(df)`, `get_case_events(df, ...)`,
`search_cases(...)`, dan exporter hanya membaca argumennya. Untuk
mengembalikan tampilan ke log aktif tanpa impor ulang, GUI cukup memanggil
`run_de(df)` (dan `run_abc(df)` untuk A–C) lagi dengan DataFrame log yang
sama, lalu mengganti daftar `AnalysisResult` yang ditampilkan. Tidak ada
cache atau state global yang perlu di-reset.

## Konsistensi pencocokan aktivitas

- `filter_endpoint` dan evidence D/E menormalkan spasi serta huruf besar/kecil.
- D memakai `filter_contains` milik A2 yang secara kontrak **case-sensitive**
  (lihat docstring modul tersebut). Pada BPIC17 nama aktivitas sudah kanonik
  (`O_Refused`, `O_Cancelled`), sehingga tidak memengaruhi angka acuan.
- Jika kelak log memakai variasi kapitalisasi, normalisasi sebaiknya
  dilakukan di loader/A1 atau disepakati ulang di A2, bukan diduplikasi di A3.

## Kendala

- Dataset BPIC17 tidak ada di workspace, sehingga validasi angka dan
  screenshot belum bisa dilakukan.
- PM4Py belum terpasang.
- Helper durasi A1 masih stub; unit test memakai test double dan test asli
  otomatis di-skip sampai A1 selesai.
- GUI PySide6 belum terpasang; integrasi panel A3 menunggu A5.

## Review dan merge

- Belum ada PR; branch A3 siap direview.
- Urutan merge yang disarankan:
  1. `feat/a3-endpoint-filter`
  2. `feat/a3-ex117-de`
  3. `feat/a3-case-explorer`
  4. `feat/a3-export-csv`
  5. `docs/a3-validation-contribution`
- Integrasi akhir dapat memakai branch `feat/a3-integration` setelah semua
  branch di atas digabung.
