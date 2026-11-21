# Lifecycle BPIC17

Dokumen ini menjelaskan bagaimana status lifecycle dibaca untuk Exercise 11.15.
Bukti diambil dari dua sumber yang dapat diperiksa:

1. pengukuran A2 pada XES BPIC17 di
   [`docs/laporan/analisis_a2_ex117_abc.md`](laporan/analisis_a2_ex117_abc.md);
2. export event Disco `exports/filter_ex1115.csv` (folder `exports/` di-gitignore).

Dataset XES tidak disertakan di repo. Script `scripts/explore_lifecycle.py`
mencetak ulang nilai lifecycle dan trace bukti dari file XES bila tersedia.

## Nilai lifecycle yang ditemukan

Pada XES BPIC17, kolom `lifecycle:transition` tersedia tanpa nilai kosong.
Sebaran yang terukur pada laporan A2:

| Lifecycle | Jumlah event |
|---|---:|
| `complete` | 475.306 |
| `suspend` | 215.402 |
| `schedule` | 149.104 |
| `start` | 128.227 |
| `resume` | 127.160 |
| `ate_abort` | 85.224 |
| `withdraw` | 21.844 |

Tujuh nilai di atas adalah yang terukur. Nilai lain tidak diklaim ada tanpa
pengukuran ulang.

Export Disco pada repo ini sudah difilter `lifecycle:transition = complete`,
sehingga seluruh 252 barisnya berstatus `complete`. Export itu tidak dapat
dipakai untuk menghitung sebaran lifecycle lengkap.

## Cara identifikasi complete

- `config.LIFECYCLE` = `"lifecycle:transition"`,
  `config.LIFECYCLE_COMPLETE` = `"complete"`.
- `get_complete_occurrences(df, activity)` menormalkan spasi dan huruf
  (`strip` + `casefold`) pada nama aktivitas maupun lifecycle, lalu hanya
  mempertahankan event yang cocok dengan aktivitas target dan berstatus
  `complete`.
- `schedule`, `start`, `suspend`, `resume`, `ate_abort`, dan `withdraw` tidak
  dihitung.
- Bila kolom lifecycle tidak ada, helper tidak crash: semua event aktivitas
  target dikembalikan dengan `UserWarning`, dan `run_11_15` menambahkan
  PERINGATAN di `notes`.
- Pencocokan nama aktivitas tidak peka huruf besar/kecil, sehingga
  `W_Assess Potential Fraud` dan `W_Assess potential fraud` diperlakukan sama.

## Perbandingan 11.15

| Varian | Jumlah case | Sumber |
|---|---:|---|
| complete-only (aturan >= 2) | 12 | `exports/filter_ex1115.csv` |
| semua status (aturan >= 2) | 303 | pembanding yang diberikan, belum diverifikasi ulang |
| semua status (angka scaffold lama) | 20 | usang, diganti |

Rincian yang dapat dibuktikan dari export Disco:

- 252 event dan 12 case.
- 25 event `W_Assess potential fraud`, semuanya `complete`.
- Semua 12 case memiliki >= 2 occurrence.
- `Application_1292983087` memiliki 3 occurrence; 11 case lain memiliki 2.

Selisih 12 vs 303 tidak dapat dijelaskan hanya dari export complete-only. Bila
aturan yang dipakai sama (>= 2 event per case), selisih pasti berasal dari event
aktivitas tersebut yang berstatus selain `complete`; tetapi jumlah dan
sebarannya harus diukur pada XES lengkap. Karena itu `run_11_15` menghitung
kedua angka dari log aktif dan menaruhnya di `notes`, bukan memakai angka
acuan. Angka 13 dan 20 pada scaffold awal tidak dipakai lagi.

## Contoh case bukti

Sumber: `exports/filter_ex1115.csv`. Waktu yang ditampilkan adalah
`Complete Timestamp`.

### Application_612471425 — 2 complete

| Waktu | Aktivitas | Lifecycle | Resource |
|---|---|---|---|
| 2016-03-07 22:19:56.219 | W_Assess potential fraud | complete | User_99 |
| 2016-03-09 15:37:17.801 | W_Assess potential fraud | complete | User_144 |

Kedua occurrence berurutan sebelum `A_Denied` dan `O_Refused` pada
2016-03-09 15:37:17. Case ini lolos dengan hitungan 2.

### Application_1292983087 — 3 complete

| Waktu | Aktivitas | Lifecycle | Resource |
|---|---|---|---|
| 2016-08-11 15:05:51.911 | W_Assess potential fraud | complete | User_90 |
| 2016-08-15 18:50:39.782 | W_Assess potential fraud | complete | User_143 |
| 2016-10-07 14:04:40.985 | W_Assess potential fraud | complete | User_138 |

Tiga occurrence pada case yang sama tetap dihitung satu case.

## Reproduksi

```powershell
python scripts/explore_lifecycle.py data/BPIC17.xes
py -3 -m pytest tests/test_ex_11_15_bpic17.py -v -s
```

Script mencetak nilai lifecycle, aktivitas yang mengandung "assess", hitungan
per lifecycle untuk aktivitas target, case lolos beserta trace contoh, dan
perbandingan dengan export Disco.
