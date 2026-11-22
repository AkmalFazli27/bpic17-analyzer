# Lifecycle BPIC17

Dokumen ini menjelaskan bagaimana status lifecycle dibaca untuk Exercise 11.15.
Bukti diambil dari pengukuran A2 pada XES BPIC17 di
[`docs/laporan/analisis_a2_ex117_abc.md`](laporan/analisis_a2_ex117_abc.md).

Dataset XES tidak disertakan di repo (di-gitignore). Pada workspace pengembangan,
file tersedia di `data/BPI Challenge 2017.xes`; script
`scripts/explore_lifecycle.py` mencetak ulang nilai lifecycle dan trace bukti
dari file XES tersebut.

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
| complete-only (aturan >= 2) | 13 | XES BPIC17; sesuai acuan PRD/Celonis |
| semua status (aturan >= 2) | 303 | dihitung dari XES oleh `run_11_15` |

Hasil pengukuran pada XES lengkap (31.509 case; 282 event `complete` aktivitas
target di seluruh log):

- 13 case memiliki >= 2 complete occurrence, dengan 27 event complete;
- 255 case lain memiliki tepat 1 complete occurrence;
- `Application_1292983087` memiliki 3 occurrence, 11 case lain memiliki 2,
  dan `Application_900460993` memiliki 2.

Selisih 13 vs 303 berasal dari event aktivitas berstatus selain `complete` yang
ikut terhitung pada varian semua status. `run_11_15` menghitung kedua angka dari
log aktif dan menaruhnya di `notes`, bukan memakai angka acuan.

## Contoh case bukti

Sumber: XES BPIC17. Waktu yang ditampilkan adalah timestamp event `complete`.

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
python scripts/explore_lifecycle.py "data/BPI Challenge 2017.xes"
py -3 -m pytest tests/test_ex_11_15_bpic17.py -v -s
```

Script mencetak nilai lifecycle, aktivitas yang mengandung "assess", hitungan
per lifecycle untuk aktivitas target, dan case lolos beserta trace contoh.
