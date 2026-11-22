# Panduan Demo Progress BPIC17 Analyzer (A1–A4)

> **Status:** demo progress, bukan demo final.
> **Durasi:** 8–10 menit (versi 5 menit ada di bagian 11).
> **Prinsip:** tunjukkan pipeline A1–A4 yang benar-benar berjalan pada BPIC17. GUI dan 11.18 adalah milestone berikutnya dan tidak diklaim selesai.

---

## 0. Pesan utama yang harus diterima dosen

1. **Backend A1–A4 sudah jalan di dataset BPIC17 asli**, bukan hanya notebook atau mock.
2. **Setiap jawaban punya rule, denominator, evidence case, dan CSV** yang bisa diperiksa ulang.
3. **GUI dan 11.18 belum selesai**; keduanya adalah milestone berikutnya. Demo ini menunjukkan progress yang jujur, bukan aplikasi final.

Kalimat pembuka yang disarankan:

> “Hari ini kami mendemokan progress Tahap 1: pipeline analisis A1–A4 yang sudah berjalan di BPIC17. GUI PySide6 dan Exercise 11.18 masih milestone berikutnya, jadi fokus demo ada pada hasil analisis, bukti case, ekspor CSV, dan test suite.”

---

## 1. Status yang boleh dan tidak boleh diklaim

| Bagian | Owner | Status | Bisa didemokan? |
|---|---|---|---|
| Loader, durations, overview, 11.22 | A1 | Backend selesai | Ya, lewat script/test |
| 11.7 A–C, `filter_contains`, penggabung 11.7 | A2 | Selesai + validasi BPIC17 | Ya |
| 11.7 D–E, Case Explorer, ekspor CSV | A3 | Selesai + validasi BPIC17 | Ya, lewat script/test/CSV |
| 11.15, lifecycle | A4 | Selesai + validasi BPIC17 | Ya |
| 11.18 | A5 | **TODO** | **Belum** |
| GUI PySide6 | A5 | **Scaffold** | **Belum fungsional** |

**Jangan mengatakan:**
- “GUI sudah selesai.”
- “11.18 sudah menghasilkan 3 case.”
- “Aplikasi final sudah bisa dipakai.”
- “Semua angka ini hard-code dari materi.”

---

## 2. Alur demo 10 menit

| Waktu | Segmen | Penanggung jawab | Yang ditampilkan |
|---|---|---|---|
| 0:00–1:00 | Pembuka, arsitektur, status | A5 / MC | Slide status, repo, PR yang sudah merge |
| 1:00–2:30 | Import + overview | A1 | Jumlah case/event, rentang waktu, mean cycle time |
| 2:30–4:30 | 11.7 A–C | A2 | Tabel A/B/C, filter `O_Accepted`, CSV |
| 4:30–6:30 | 11.7 D–E + Explorer + CSV | A3 | Tabel D/E, case C∩D, counterexample E, timeline, CSV |
| 6:30–8:00 | 11.15 | A4 | 13 complete-only, trace dua complete occurrence |
| 8:00–8:45 | 11.22 | A1 | Count, persentase, urutan `O_Cancelled` → `O_Accepted` |
| 8:45–9:30 | Status GUI/11.18 + next | A5 | Scaffold, `docs/ui_flow.md`, rencana |
| 9:30–10:00 | Q&A | Semua | Setiap anggota menjawab bagiannya |

Kalau waktu hanya 5 menit, pakai versi di bagian 11.

---

## 3. Persiapan teknis H-1

### 3.1 Dependency

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -c "import pm4py, PySide6, pandas; print('OK')"
```

Di mesin tanpa `pm4py`, dua test loader akan gagal karena `import pm4py` di test, bukan karena logika analisis. Itu masalah environment, bukan bug aplikasi. Pastikan laptop demo sudah lengkap.

### 3.2 Dataset

Dataset tidak masuk repo (gitignored). Pastikan ada:

```text
datasets\BPI Challenge 2017.xes.gz
```

Untuk loader A1 dan script 11.15, dekompres sekali:

```powershell
python -c "import gzip, shutil; shutil.copyfileobj(gzip.open(r'datasets\BPI Challenge 2017.xes.gz','rb'), open(r'data\BPIC17.xes','wb'))"
```

> Catatan: `load_xes` saat ini hanya menerima `.xes`. Script A2 bisa membaca `.xes.gz` lewat PM4Py, tetapi `explore_lifecycle.py` praktis membutuhkan `.xes` hasil dekompres.

### 3.3 Pre-run wajib

Jalankan seluruh demo sekali sebelum presentasi:

```powershell
python scripts\demo_backend.py --dataset "datasets\BPI Challenge 2017.xes.gz" --output-dir "exports\demo"
python scripts\analyze_a2_ex117_abc.py --dataset "datasets\BPI Challenge 2017.xes.gz"
python scripts\explore_lifecycle.py "data\BPIC17.xes" --samples 3
python -m pytest -q
```

Simpan:
- output terminal,
- CSV di `exports\demo\` dan `exports\a2_ex117_abc\`,
- screenshot,
- rekaman video 3–5 menit sebagai fallback.

### 3.4 Script demo

Repo sudah punya `scripts\demo_backend.py` untuk menjalankan A1–A4 end-to-end:

```text
1. Load dataset (.xes atau .xes.gz)
2. build_overview
3. run_11_7          -> A-E
4. run_11_15         -> 13 vs 303
5. run_11_22         -> count + persentase + contoh pasangan
6. Pilih case bukti dari hasil (bukan hard-code):
   - C ∩ D
   - E yang event terakhirnya O_Cancelled
   - O_Cancelled di tengah trace (tidak lolos E)
   - 11.15 dengan dua complete occurrence
7. get_case_events + case_memberships
8. export_summary + export_cases -> exports\demo\
9. Cetak versi Python/PM4Py/pandas
```

Perintah demo:

```powershell
python scripts\demo_backend.py --dataset "datasets\BPI Challenge 2017.xes.gz" --output-dir "exports\demo"
```

Opsi yang tersedia:

```text
--section all|load,overview,11.7,11.15,11.22,cases,export,versions
--max-events 20   # 0 = tampilkan semua event
--no-export       # lewati ekspor CSV
```

Kalau script gagal karena environment, gunakan jalur cadangan di bagian 10. Jangan mengetik perintah panjang secara live.

---

## 4. Pembuka — A5 / MC (45–60 detik)

### Yang dijelaskan

- Ini demo progress, bukan demo final.
- Arsitektur: `core` → `analysis` → `explorer/export` → `GUI`.
- A1–A4 sudah merge; GUI dan 11.18 masih dikerjakan.

### Yang ditampilkan

- Slide status (tabel bagian 1).
- `git log --oneline -10` atau screenshot PR yang sudah merge.
- `docs\requirements_matrix.md`.

### Contoh kalimat

> “Repo ini sudah memiliki backend A1–A4 yang tervalidasi pada BPIC17. Yang belum adalah GUI dan 11.18. Karena itu demo hari ini menunjukkan hasil analisis dan bukti case terlebih dahulu, lalu kami jelaskan rencana integrasi GUI.”

---

## 5. A1 — Loader, overview, dan 11.22

### Yang dijelaskan

1. **`load_xes`** membaca XES menjadi DataFrame dengan kontrak kolom wajib, timestamp UTC, dan `_order`.
2. **`_order`** diberikan sebelum sorting agar event dengan timestamp sama tetap mengikuti urutan sumber.
3. **`build_overview`** menghasilkan jumlah case, jumlah event, rentang waktu, mean cycle time, dan hitungan aktivitas.
4. **`run_11_22`** mencari case di mana `O_Cancelled` muncul sebelum `O_Accepted`; event tidak harus bersebelahan, dan case dihitung sekali.
5. **Cycle time** selalu dihitung dari trace utuh, bukan dari event yang tersisa setelah filter.

### Yang ditampilkan

```powershell
# Jika memakai demo_backend.py
python scripts\demo_backend.py --dataset "datasets\BPI Challenge 2017.xes.gz" --section load,overview,11.22
```

Atau test dan script yang ada:

```powershell
python -m pytest -q tests\test_loader.py tests\test_durations.py tests\test_overview.py tests\test_ex_11_22.py -v
```

Tampilkan:

- **31.509 case**, **1.202.267 event**, **26 aktivitas**.
- Rentang timestamp: **2016-01-01 09:51:15 UTC — 2017-02-01 14:11:03 UTC**.
- Mean cycle time seluruh case: **21,90 hari**.
- Hasil 11.22: jumlah case, persentase, dan contoh pasangan `O_Cancelled` → `O_Accepted` dengan posisi event.

> 11.22 belum punya angka validasi BPIC17 di dokumentasi. Jangan hafalkan angka; tunjukkan output yang dihitung saat demo.

### Urutan 60–90 detik

1. “Ini loader A1. Kolom wajib, timestamp, dan `_order` sudah distandarkan.”
2. “Overview: 31.509 case, 1.202.267 event, rentang 13 bulan, mean 21,9 hari.”
3. “11.22 mencari urutan, bukan endpoint. `O_Cancelled` boleh muncul jauh sebelum `O_Accepted`.”
4. “Case dihitung sekali, dan durasinya dari trace utuh.”

### Pertanyaan yang mungkin muncul

| Pertanyaan | Jawaban |
|---|---|
| Kenapa perlu `_order`? | Karena timestamp bisa sama; `_order` menjaga urutan asli event. |
| Kenapa cycle time tidak dihitung dari event yang difilter? | Filter memilih case, bukan membuang event. Durasi harus dari trace utuh agar tidak bias. |
| Apakah 11.22 sama dengan 11.7 E? | Tidak. 11.22 level case dan butuh urutan; 11.7 E melihat event terakhir. |

### Jangan klaim

- “11.22 sudah divalidasi pada BPIC17” — backend selesai, tetapi belum ada laporan validasi BPIC17 untuk 11.22.
- “Overview adalah GUI” — ini masih output backend.

---

## 6. A2 — Exercise 11.7 A–C

### Yang dijelaskan

1. **`filter_contains`** mengembalikan **case ID unik** untuk case yang memuat activity tertentu; bukan DataFrame yang event-nya dibuang.
2. **11.7 A** = total case pada log aktif.
3. **11.7 B** = mean cycle time seluruh case.
4. **11.7 C** = case yang memuat `O_Accepted`; denominator tetap seluruh case.
5. **`run_11_7`** menggabungkan `run_abc` (A2) dan `run_de` (A3) tanpa menduplikasi logika.

### Yang ditampilkan

```powershell
python scripts\analyze_a2_ex117_abc.py --dataset "datasets\BPI Challenge 2017.xes.gz"
```

Tampilkan output:

| Butir | Hasil |
|---|---|
| 11.7 A | 31.509 case |
| 11.7 B | 21,90 hari |
| 11.7 C | 17.228 case / 18,13 hari |

Lalu buka:

- `exports\a2_ex117_abc\summary.csv`
- `exports\a2_ex117_abc\11_7_c_case_ids.csv`
- `exports\a2_ex117_abc\11_7_c_evidence.csv`

Tunjukkan bahwa CSV memakai `utf-8-sig` dan memuat case ID, rule, serta denominator.

Test pendukung:

```powershell
python -m pytest -q tests\test_ex_11_7_abc.py -v
```

### Urutan 60–90 detik

1. “A: total case 31.509.”
2. “B: mean cycle time 21,9 hari, dihitung dari trace utuh.”
3. “C: 17.228 case memuat `O_Accepted`, atau 54,68%.”
4. “Filter mengembalikan case ID; event tidak dibuang sebelum durasi dihitung.”
5. “CSV membuka dengan benar di Excel karena `utf-8-sig`.”

### Pertanyaan yang mungkin muncul

| Pertanyaan | Jawaban |
|---|---|
| Kenapa C 17.228? | Karena `O_Accepted` muncul di 17.228 case pada log aktif. |
| Apakah C dan D eksklusif? | Tidak. Case bisa punya `O_Accepted` dan `O_Refused`; itu dibahas A3. |
| Kenapa denominator 31.509? | Denominator adalah seluruh case pada log aktif, bukan hanya case yang lolos filter. |
| Apakah script ini menjalankan D/E? | Tidak. Script A2 hanya A–C; D/E ada di A3 dan penggabung `run_11_7`. |

---

## 7. A3 — Exercise 11.7 D–E, Case Explorer, dan CSV

### Yang dijelaskan

1. **11.7 D** = case yang **memuat** `O_Refused`, bukan case yang berakhir `O_Refused`.
2. **11.7 E** = event **terakhir** case adalah `O_Cancelled`; `O_Cancelled` di tengah trace tidak lolos.
3. **C dan D tidak eksklusif**; satu case bisa masuk C dan D, tetapi dihitung sekali per analisis.
4. **Endpoint E** memakai urutan `(timestamp, _order)` agar event dengan timestamp sama tetap stabil.
5. **Cycle time** dari trace utuh; evidence memuat posisi event di trace.
6. **Case Explorer** menampilkan event, lifecycle, resource, posisi, dan membership analisis.
7. **CSV** memuat case ID, rule, denominator, dan evidence; encoding `utf-8-sig`.

### Yang ditampilkan

| Butir | Hasil |
|---|---|
| 11.7 D | 3.720 case / 31.509 / 11,81% / 16,88 hari / 4.695 evidence |
| 11.7 E | 4.436 case / 31.509 / 14,08% / 23,51 hari / 4.436 evidence |

Tampilkan juga:

- Satu case **C ∩ D** yang punya `O_Accepted` dan `O_Refused`.
- Satu case **E** yang event terakhirnya `O_Cancelled`.
- Satu **counterexample**: case dengan `O_Cancelled` di tengah trace, lalu tunjukkan case itu tidak masuk E.
- Timeline Case Explorer dengan kolom `position`, `timestamp`, `activity`, `lifecycle`, `resource`, `role`.
- CSV `summary.csv` dan `cases.csv`; buka di Excel.
- Test: `pytest -q tests\test_ex_11_7_de.py tests\test_exporter.py -v`.

### Urutan 90 detik

1. “D: rule-nya case memuat `O_Refused`. Hasilnya **3.720 dari 31.509 case**, mean **16,88 hari**, dengan **4.695 evidence**.”
2. “E: rule-nya event terakhir adalah `O_Cancelled`. Hasilnya **4.436 case**, mean **23,51 hari**.”
3. “Case ini punya `O_Accepted` dan `O_Refused`; masuk C dan D, tetapi dihitung sekali.”
4. “Case ini punya `O_Cancelled` di tengah trace; tidak masuk E karena bukan event terakhir.”
5. “Explorer menunjukkan posisi event dan resource; CSV memuat case ID, rule, denominator.”
6. “Durasi tetap dari trace utuh, bukan dari event yang tersisa setelah filter.”

### Pertanyaan yang mungkin muncul

| Pertanyaan | Jawaban |
|---|---|
| Kenapa D 3.720 tetapi evidence 4.695? | Satu case bisa punya beberapa event `O_Refused`; case dihitung sekali, evidence mencatat semua event pemicu. |
| Kenapa E 4.436 dan evidence 4.436? | Karena E hanya memakai satu event terakhir per case. |
| Apakah D membuang event? | Tidak. D mengembalikan case ID; cycle time dihitung dari trace utuh. |
| Bagaimana urutan event dengan timestamp sama? | Memakai `(timestamp, _order)`. |
| Apakah C dan D saling eksklusif? | Tidak. Case bisa memenuhi keduanya dan dihitung di kedua analisis, tetapi sekali per analisis. |

### Jangan klaim

- “Case Explorer dan CSV sudah ada di GUI” — saat ini masih fungsi backend dan script/test.
- “D dan E memfilter event” — yang difilter adalah case.

---

## 8. A4 — Exercise 11.15 dan lifecycle

### Yang dijelaskan

1. **11.15** = case dengan minimal **dua complete occurrence** aktivitas `W_Assess Potential Fraud`.
2. **Complete-only** adalah jawaban utama; `schedule`, `start`, `suspend`, `ate_abort`, dan status lain diabaikan.
3. **`get_complete_occurrences`** mengambil occurrence berstatus complete dan dipakai juga oleh 11.18.
4. **Varian semua status** dihitung sebagai pembanding, bukan jawaban utama.
5. **Cycle time** dari trace utuh; evidence memuat semua event complete yang dihitung.

### Yang ditampilkan

```powershell
python scripts\explore_lifecycle.py "data\BPIC17.xes" --samples 3
```

Tampilkan:

- Sebaran lifecycle: `complete` 475.306; `suspend` 215.402; `schedule` 149.104; `start` 128.227; `resume` 127.160; `ate_abort` 85.224; `withdraw` 21.844.
- **13 case complete-only** dengan **27 event complete**.
- **303 case** pada varian semua status dengan aturan ≥ 2.
- Trace contoh dengan posisi event dan tanda `complete target`.
- `docs\lifecycle_bpic17.md`.
- Test: `pytest -q tests\test_ex_11_15.py -v`; test BPIC17 jika dataset tersedia.

### Urutan 60–90 detik

1. “11.15 mencari dua complete occurrence aktivitas yang sama.”
2. “Jawaban utama kami **13 case**, dengan 27 event complete.”
3. “Kalau semua status ikut dihitung, angkanya menjadi **303 case**; ini varian pembanding.”
4. “Perbedaan dengan Disco 20 disebabkan definisi lifecycle/filter yang berbeda; kami jelaskan di notes, bukan memaksakan angka.”
5. “Trace contoh menunjukkan dua event complete pada case yang sama.”

### Pertanyaan yang mungkin muncul

| Pertanyaan | Jawaban |
|---|---|
| Kenapa 13, bukan 20? | 13 adalah complete-only sesuai definisi soal. 20 adalah angka Disco yang ikut menghitung status non-complete. |
| Lalu 303 itu apa? | Varian semua status dengan aturan ≥ 2 yang dihitung aplikasi dari XES. Ini bukan angka Disco 20; definisinya berbeda. |
| Apakah `schedule` dihitung? | Tidak, untuk jawaban utama. Hanya `complete`. |
| Apakah case dihitung dua kali jika ada tiga occurrence? | Tidak; case dihitung sekali. |

### Jangan klaim

- “303 sama dengan 20” — bukan.
- “11.15 memakai semua lifecycle” — jawaban utama complete-only.

---

## 9. A5 — Integrasi, GUI, dan 11.18

### Yang dijelaskan

1. **Arsitektur integrasi:** `core` → `analysis` → `explorer/export` → `GUI`.
2. **GUI dirancang** memakai PySide6, worker thread agar tidak freeze, panel tipis yang memanggil fungsi analisis.
3. **Status GUI:** baru scaffold `QLabel`; belum ada import, overview, panel 11.7, explorer, atau export yang bisa diklik.
4. **11.18** adalah same-resource complete occurrence: group per `(case, resource)`, resource kosong dikecualikan, case lolos jika ada resource dengan count ≥ 2.
5. **11.18 belum diimplementasikan**; angka 3 complete-only / 8 Disco adalah acuan, bukan hasil aplikasi.
6. **Next milestone:** GUI vertical slice, 11.18, screenshot, validasi final.

### Yang ditampilkan

- `docs\requirements_matrix.md` — status F01–F07 dan GUI.
- `docs\ui_flow.md` — alur `Impor XES → Overview → Pilih Latihan → Jalankan → Jawaban → Periksa Case → Ekspor`.
- `src\bpic17\gui\main_window.py` — tunjukkan bahwa masih scaffold.
- `python main.py` hanya jika `PySide6` terpasang; beri label “scaffold, bukan aplikasi fungsional”.
- `docs\planning\PLAN_ANGGOTA_5.md` — rencana panel dan 11.18.
- Riwayat PR/commit yang sudah merge.

### Urutan 45–60 detik

1. “A1–A4 sudah merge dan tervalidasi; GUI belum.”
2. “Rencana GUI: import, overview, 11.7, 11.15, 11.18, 11.22, explorer, export.”
3. “11.18 aturannya same-resource complete; belum diimplementasikan, jadi tidak kami tampilkan sebagai hasil.”
4. “Langkah berikutnya: vertical slice GUI, lalu 11.18, screenshot, dan validasi final.”

### Pertanyaan yang mungkin muncul

| Pertanyaan | Jawaban |
|---|---|
| Kapan GUI selesai? | Milestone berikutnya; backend sudah siap disambungkan. |
| Apakah 11.18 sudah bisa didemokan? | Belum. Jangan tampilkan angka 3/8 sebagai hasil aplikasi. |
| Kenapa GUI belum? | Fokus Tahap 1 ada pada backend dan validasi; GUI butuh worker, panel, dan test integrasi. |
| Apakah aplikasi bisa jalan tanpa edit kode? | Entry point `main.py` ada, tetapi GUI masih scaffold; ini belum demo final. |

---

## 10. Penutup — A5 / MC (30 detik)

> “Yang sudah selesai: backend A1–A4, validasi BPIC17, Case Explorer, ekspor CSV, dan test suite. Yang belum: GUI fungsional dan 11.18. Rencana berikutnya adalah GUI vertical slice, 11.18, screenshot, dan validasi final. Terima kasih.”

Setelah itu buka Q&A. Setiap anggota menjawab bagiannya masing-masing.

---

## 11. Versi 5 menit

| Waktu | Segmen | Penanggung jawab |
|---|---|---|
| 0:00–0:30 | Pembuka + status | A5 |
| 0:30–1:30 | Load + overview | A1 |
| 1:30–2:30 | 11.7 A–C | A2 |
| 2:30–4:00 | 11.7 D–E + satu case + CSV | A3 |
| 4:00–4:40 | 11.15 | A4 |
| 4:40–5:00 | Status GUI/11.18 + next | A5 |

Yang dipotong: 11.22, detail lifecycle, dan Q&A panjang. Kalau masih terlalu panjang, potong A2 menjadi satu slide angka dan fokus ke A3/A4.

---

## 12. Rencana cadangan

| Masalah | Tindakan |
|---|---|
| `pm4py` tidak terpasang | Jangan debug live. Putar video/screenshot dan jelaskan hasil yang sudah tercatat. |
| Dataset tidak ada | Tunjukkan CSV, screenshot, dan video; jelaskan dataset gitignored. |
| Import BPIC17 lambat | Pre-load sebelum demo; atau gunakan hasil pre-run dan CSV. |
| GUI crash | Jangan debugging di depan dosen; kembali ke slide status dan video. |
| Terminal terlalu kecil | Zoom font, perkecil resolusi, gunakan tema kontras. |
| Waktu habis | Potong 11.22 dan detail A5; sisakan A3/A4 dan CSV. |
| Dosen minta GUI | Akui GUI belum selesai; tunjukkan `docs/ui_flow.md` dan rencana vertical slice. Jangan memaksakan scaffold sebagai aplikasi. |

---

## 13. Checklist H-1

- [ ] `pip install -r requirements.txt` berhasil.
- [ ] `pm4py` dan `PySide6` terpasang.
- [ ] Dataset BPIC17 tersedia.
- [ ] `data\BPIC17.xes` sudah didekompres.
- [ ] `pytest -q` dijalankan; hasil dicatat.
- [ ] Script A2 dijalankan; CSV tersimpan.
- [ ] Script 11.15 dijalankan; output disimpan.
- [ ] `scripts\demo_backend.py` sudah diuji pada log sintetis dan dataset BPIC17.
- [ ] Screenshot dan video fallback siap.
- [ ] Slide status dan arsitektur siap.
- [ ] Pembagian pembicara disepakati.
- [ ] Rehearsal minimal sekali dengan timer.

## 14. Checklist hari-H

- [ ] Notifikasi dimatikan.
- [ ] Terminal dibuka di root repo.
- [ ] Virtual environment aktif.
- [ ] Dataset path benar.
- [ ] Demo dijalankan sekali dari awal.
- [ ] CSV contoh sudah terbuka di Excel.
- [ ] Video fallback siap.
- [ ] Air minum dan timer siap.

---

## 15. Lampiran A — Angka validasi

Angka ini adalah pembanding dari dokumentasi, bukan nilai yang ditulis di kode. Aplikasi menghitung ulang dari log aktif.

| Butir | Hasil tercatat | Catatan |
|---|---|---|
| 11.7 A | 31.509 case | Total case |
| 11.7 B | 21,90 hari | Mean seluruh case |
| 11.7 C | 17.228 case / 18,13 hari | Memuat `O_Accepted` |
| 11.7 D | 3.720 case / 16,88 hari | Memuat `O_Refused`; 4.695 evidence |
| 11.7 E | 4.436 case / 23,51 hari | Event terakhir `O_Cancelled` |
| 11.15 | 13 case complete-only | 27 event complete; varian semua status 303 |
| 11.18 | 3 complete-only / 8 Disco | **Belum diimplementasikan** |
| 11.22 | Dihitung saat demo | Belum ada angka validasi BPIC17 |

---

## 16. Lampiran B — Peta file

| File | Fungsi |
|---|---|
| `src\bpic17\core\loader.py` | `load_xes`, `validate_log` |
| `src\bpic17\core\durations.py` | Durasi case, mean cycle time |
| `src\bpic17\core\overview.py` | `build_overview` |
| `src\bpic17\core\filters_contains.py` | `filter_contains` |
| `src\bpic17\core\filters_endpoint.py` | `filter_endpoint` |
| `src\bpic17\core\filters.py` | `get_complete_occurrences` |
| `src\bpic17\analysis\ex_11_7_abc.py` | 11.7 A–C |
| `src\bpic17\analysis\ex_11_7_de.py` | 11.7 D–E |
| `src\bpic17\analysis\ex_11_7.py` | Penggabung A–E |
| `src\bpic17\analysis\ex_11_15.py` | 11.15 |
| `src\bpic17\analysis\ex_11_18.py` | 11.18 (stub) |
| `src\bpic17\analysis\ex_11_22.py` | 11.22 |
| `src\bpic17\explorer\case_detail.py` | Case Explorer |
| `src\bpic17\export\exporter.py` | Ekspor CSV |
| `src\bpic17\gui\main_window.py` | GUI scaffold |
| `scripts\analyze_a2_ex117_abc.py` | Demo/validasi A2 |
| `scripts\explore_lifecycle.py` | Demo/validasi 11.15 |
| `scripts\demo_backend.py` | Demo terpadu A1–A4 dan ekspor CSV |
| `docs\laporan\analisis_a2_ex117_abc.md` | Laporan validasi A/B/C/D/E |
| `docs\lifecycle_bpic17.md` | Laporan lifecycle 11.15 |
| `docs\requirements_matrix.md` | Status F01–F07 |
| `docs\ui_flow.md` | Rencana alur GUI |

---

## 17. Lampiran C — Command cheat sheet

```powershell
# Aktivasi
.\.venv\Scripts\Activate.ps1

# Cek dependency
python -c "import pm4py, PySide6, pandas; print('OK')"

# Dekompres dataset
python -c "import gzip, shutil; shutil.copyfileobj(gzip.open(r'datasets\BPI Challenge 2017.xes.gz','rb'), open(r'data\BPIC17.xes','wb'))"

# A2: A-C + CSV
python scripts\analyze_a2_ex117_abc.py --dataset "datasets\BPI Challenge 2017.xes.gz"

# A4: 11.15
python scripts\explore_lifecycle.py "data\BPIC17.xes" --samples 3

# Test
python -m pytest -q

# Test terarah
python -m pytest -q tests\test_loader.py tests\test_overview.py tests\test_ex_11_7_de.py tests\test_ex_11_15.py tests\test_ex_11_22.py tests\test_exporter.py -v

# Demo terpadu (setelah script dibuat)
python scripts\demo_backend.py --dataset "datasets\BPI Challenge 2017.xes.gz" --output-dir "exports\demo"
```

---

## 18. Lampiran D — Kerangka slide

1. Judul: “Demo Progress Tahap 1 — BPIC17 Analyzer”.
2. Masalah dan scope: 8 butir jawaban + F01–F07.
3. Arsitektur: core → analysis → explorer/export → GUI.
4. Status matrix: selesai / scaffold / TODO.
5. Overview: 31.509 case, 1.202.267 event.
6. 11.7 A–E: tabel rule, jumlah, denominator, mean.
7. Bukti case: C∩D, E endpoint, counterexample.
8. 11.15: 13 complete-only vs 303 semua status.
9. 11.22: count, persentase, urutan.
10. Explorer + CSV.
11. Testing: `pytest`, edge case.
12. Kendala dan next: GUI, 11.18, screenshot, validasi final.

---

## 19. Lampiran E — Larangan saat demo

- Jangan menampilkan notebook/console sebagai “aplikasi final”.
- Jangan mengklaim GUI atau 11.18 selesai.
- Jangan menghafal angka tanpa bisa menjelaskan cara memperolehnya.
- Jangan mengedit kode saat demo.
- Jangan membuang event sebelum menghitung cycle time.
- Jangan menghitung satu case berkali-kali untuk satu analisis.
- Jangan memakai angka Disco sebagai nilai yang di-hard-code.
- Jangan debugging live jika ada fallback video/screenshot.

---

## 20. Lampiran F — Pertanyaan dosen yang mungkin muncul

| Pertanyaan | Jawaban singkat |
|---|---|
| Di mana aturan filter ditulis? | Di `rule` pada `AnalysisResult` dan `docs\definisi_filter.md`. |
| Apakah angka dihitung dari data? | Ya; tidak ada angka jawaban yang di-hard-code. |
| Bagaimana membuktikan case C juga D? | Buka case C∩D di Case Explorer; membership menunjukkan C dan D. |
| Bagaimana membuktikan E bukan sekadar memuat `O_Cancelled`? | Tunjukkan case dengan `O_Cancelled` di tengah trace yang tidak masuk E. |
| Kenapa cycle time berbeda antar-analisis? | Karena kumpulan case berbeda; durasi tetap dari trace utuh. |
| Kenapa 11.15 13, bukan 20? | 13 complete-only; 20 adalah interpretasi Disco yang ikut menghitung non-complete. |
| Apakah 11.18 sudah selesai? | Belum; itu milestone berikutnya. |
| Apakah aplikasi bisa dipakai tanpa notebook? | Backend bisa; GUI fungsional belum. Ini demo progress, bukan demo final. |
| Apa bukti test-nya? | `pytest -q`; di mesin lengkap target 107 passed, 3 skipped. |
| Apa next step? | GUI vertical slice, 11.18, screenshot, validasi final. |
```
