# PRD — BPIC17 Analyzer Desktop

**Nama produk:** BPIC17 Analyzer Desktop  
**Versi:** 1.0 (draft untuk disetujui)  
**Tanggal:** 19 November 2026  
**Status:** Draft  
**Basis:** Instruksi Proyek Tahap 1 (versi 16 November 2026), `BPIC-2017.pdf`, `Pembagian_Tugas_dan_Struktur_Project_BPIC17.md`  
**Tim:** 5 mahasiswa. PDF instruksi menulis 4 mahasiswa; kelompok ini 5 orang dan **wajib memiliki persetujuan dosen tertulis**.

---

## 1. Ringkasan

BPIC17 Analyzer Desktop adalah aplikasi desktop Python untuk mengimpor event log BPI Challenge 2017 (`.xes`), menghitung jawaban Exercise 11.7 (A–E), 11.15, 11.18, dan 11.22 secara dinamis, menampilkan bukti case, dan mengekspor hasil ke CSV.

Aplikasi harus bisa dijalankan tanpa membuka notebook dan tanpa mengedit source code. Semua angka dihitung dari log yang dipilih pengguna; tidak ada jawaban hard-coded.

## 2. Latar belakang dan masalah

Mahasiswa perlu memahami semantik event log: case, event, activity, lifecycle, resource, trace, dan cycle time. Latihan Bab 11 meminta jawaban yang bergantung pada aturan filter yang berbeda:

- `contains` untuk `O_Accepted` dan `O_Refused`;
- `endpoint` untuk `O_Cancelled`;
- `complete occurrence` untuk `W_Assess Potential Fraud`;
- `same resource` untuk 11.18;
- `eventually follows` untuk 11.22.

Kesalahan umum: menghitung event sebagai case, membuang event sebelum menghitung cycle time, mengabaikan lifecycle, dan mencampur analisis level offer dengan level case. Aplikasi ini harus mencegah kesalahan tersebut lewat kontrak data, aturan filter yang eksplisit, dan bukti case yang bisa diperiksa.

## 3. Tujuan dan metrik sukses

### Tujuan

1. Menyediakan aplikasi desktop yang menjawab 8 butir soal wajib dari BPIC17.
2. Menampilkan aturan filter, jumlah case, denominator, persentase, mean cycle time, dan daftar case ID.
3. Menyediakan Case Explorer dan ekspor CSV yang bisa ditelusuri ke case ID.
4. Menyediakan bukti event untuk 11.15, 11.18, dan 11.22.
5. Menjaga hasil tetap reproducible dengan versi dependency yang tercatat.

### Metrik sukses

| Metrik | Target |
|---|---|
| F01–F07 berfungsi di BPIC17 | 100% |
| Jawaban 11.7 A–E tampil | 5/5 |
| Jawaban 11.15, 11.18, 11.22 tampil | 3/3 |
| Hasil 11.15 complete-only | 13 case (20 versi Disco dijelaskan) |
| Hasil 11.18 complete-only | 3 case (8 versi Disco dijelaskan) |
| 11.7 A | 31.509 case |
| 11.7 B | ±21,9 hari |
| 11.7 C | 17.228 case, ±18,1 hari |
| 11.7 D | 3.720 case, ±16,8 hari |
| 11.7 E | 4.436 case, ±23 hari |
| CSV bisa dibuka di Excel | Ya, `utf-8-sig` |
| Aplikasi jalan di komputer lain | `pip install -r requirements.txt` lalu `python main.py` |
| Unit test lulus | 100% |

> Angka acuan hanya untuk validasi dan test referensi. Angka tersebut **tidak boleh** menjadi konstanta jawaban di kode produksi.

## 4. Pengguna

| Pengguna | Kebutuhan |
|---|---|
| Mahasiswa/analis | Impor XES, jalankan latihan, lihat jawaban dan bukti, ekspor CSV |
| Dosen/penguji | Memeriksa aturan filter, denominator, bukti case, dan reproducibility |
| Anggota tim | Menjalankan modul masing-masing, unit test, dan integrasi GUI |

## 5. Ruang lingkup

### In scope

- Impor dan validasi XES BPIC17.
- Overview: total case, total event, frekuensi aktivitas, rentang waktu, mean cycle time, tabel durasi per case.
- Exercise 11.7 A–E.
- Exercise 11.15 dengan lifecycle complete-only.
- Exercise 11.18 dengan resource sama dan penanganan resource kosong.
- Exercise 11.22 level case, `i < j`, tidak harus bertetangga.
- Case Explorer: pencarian case, rincian event, validitas kategori.
- Ekspor CSV ringkasan dan daftar case.
- Progress/status untuk impor dan analisis.
- Menu About berisi versi Python, PM4Py, pandas, PySide6, dan aplikasi.

### Out of scope

- Alpha Miner, Heuristics Miner, Inductive Miner, Petri net discovery.
- Analisis level offer sebagai jawaban utama 11.22 (boleh sebagai analisis tambahan berlabel).
- Edit/penulisan ulang XES.
- Database server, autentikasi, multiuser.
- Cloud deployment.
- Laporan PDF/HTML otomatis (opsional, bukan wajib).
- DFG/process map (opsional).

## 6. Kebutuhan fungsional

### F01 — Impor dan validasi event log XES

| Kebutuhan | Kriteria penerimaan |
|---|---|
| Pilih file `.xes` lewat dialog file | File terbaca atau pesan error jelas |
| Impor memakai PM4Py | `pm4py.read_xes` + konversi ke pandas DataFrame |
| Tambah `_order` | Kolom `_order` berisi urutan baris asli |
| Urutkan event | `(case:concept:name, time:timestamp, _order)` |
| Validasi atribut wajib | `case:concept:name`, `concept:name`, `time:timestamp` |
| Deteksi atribut opsional | `lifecycle:transition`, `org:resource` |
| Tampilkan info | Nama file, status, jumlah case, jumlah event, daftar atribut |
| Error | File bukan XES, file rusak, kolom wajib hilang, timestamp tidak terbaca |

### F02 — Overview dan statistika dasar

| Kebutuhan | Kriteria penerimaan |
|---|---|
| Total case dan event | Angka tampil dan bisa diverifikasi |
| Frekuensi aktivitas | Tabel activity → count |
| Rentang waktu | Timestamp minimum dan maksimum |
| Mean cycle time | Dalam hari, desimal |
| Durasi per case | Tabel case ID + durasi, bisa dicari |
| Satuan dan ketelitian | Ditampilkan di UI |

### F03 — Exercise 11.7 A–E

| Kode | Aturan | Output wajib |
|---|---|---|
| 11.7 A | Unique case di seluruh log aktif | Jumlah case |
| 11.7 B | Mean cycle time seluruh case | Mean hari |
| 11.7 C | Case memuat ≥1 `O_Accepted` | Jumlah, mean, case IDs, evidence |
| 11.7 D | Case memuat ≥1 `O_Refused` | Jumlah, mean, case IDs, evidence |
| 11.7 E | Event terakhir adalah `O_Cancelled` | Jumlah, mean, case IDs, evidence |

Aturan C dan D **tidak eksklusif**. Case yang punya `O_Refused` dan `O_Accepted` boleh lolos keduanya. Cycle time selalu dihitung dari trace utuh, bukan dari event yang sudah difilter.

### F04 — Exercise 11.15

| Kebutuhan | Kriteria penerimaan |
|---|---|
| Filter complete-only | Hanya `lifecycle:transition == "complete"` |
| Hitung occurrence per case | `details["complete_counts"]` |
| Case lolos | ≥2 complete occurrence |
| Output | Jumlah case, case IDs, jumlah per case, evidence |
| Fallback lifecycle | Jika kolom tidak ada: warning di `notes`, semua event dianggap complete |
| Perbandingan | Complete-only vs semua event dijelaskan (13 vs 20) |

### F05 — Exercise 11.18

| Kebutuhan | Kriteria penerimaan |
|---|---|
| Dasar | Complete occurrence dari F04 |
| Grouping | Per `(case, resource)` |
| Case lolos | Ada resource dengan ≥2 complete occurrence |
| Resource kosong | `NaN`, `None`, `""`, dan whitespace **tidak** dianggap satu resource |
| Output | Resource ID, jumlah per resource, case IDs, evidence |
| Perbandingan | 3 complete-only vs 8 Disco dijelaskan |

### F06 — Exercise 11.22

| Kebutuhan | Kriteria penerimaan |
|---|---|
| Aturan | Ada pasangan posisi `i < j`: `O_Cancelled` di `i`, `O_Accepted` di `j` |
| Tetangga | Tidak harus bertetangga |
| Case-level | Satu case dihitung sekali |
| Output | Jumlah case, persentase, denominator, pasangan bukti, timeline |
| Pemisahan | Tidak disamakan dengan 11.7 E |
| Offer-level | Jika dibuat, diberi label analisis tambahan |

### F07 — Case Explorer, jejak analisis, dan ekspor

| Kebutuhan | Kriteria penerimaan |
|---|---|
| Daftar case hasil analisis | Bisa dicari dan dipilih |
| Rincian case | Timestamp, activity, lifecycle, resource, posisi |
| Validitas kategori | Case ditandai lolos 11.7 C, 11.22, dst. |
| Aturan dan denominator | Tampil di setiap output |
| Ekspor ringkasan | CSV semua hasil |
| Ekspor case | CSV case ID + evidence opsional |
| Reset/re-run | Kembali ke log aktif tanpa re-import |

## 7. Definisi operasional

| Istilah | Definisi |
|---|---|
| Case/trace | Satu instance proses dengan case ID yang sama |
| Event | Satu baris log dengan activity, timestamp, lifecycle, resource |
| Activity | Nilai `concept:name` |
| Cycle time | `max(timestamp) − min(timestamp)` per case, dalam hari |
| Contains | Case dipilih jika minimal satu event memiliki activity tertentu |
| Endpoint | Case dipilih jika event terakhir pada urutan trace memenuhi kondisi |
| Complete occurrence | Event dengan `lifecycle:transition == "complete"` |
| Same resource | ≥2 complete occurrence pada case yang sama memiliki `org:resource` identik dan tidak kosong |
| Eventually follows | Ada `i < j` dengan activity pertama di `i` dan activity kedua di `j` |
| Denominator | Jumlah seluruh case pada log aktif |
| Persentase | `n_cases / denominator × 100` |

**Aturan urutan event:** urutkan dengan `(case:concept:name, time:timestamp, _order)`. `_order` menjamin urutan stabil saat timestamp sama.

**Log aktif:** log yang sedang dimuat pengguna. Filter analisis tidak mengubah denominator kecuali pengguna secara eksplisit memuat log baru.

## 8. Alur UX

```
Impor XES
  → Overview
    → Pilih Latihan
      → Jalankan Analisis
        → Lihat Jawaban (rule, n_cases, denominator, percentage, mean)
          → Periksa Case (case table, timeline, evidence)
            → Ekspor CSV
```

Navigasi minimal: sidebar atau tab dengan item Dataset, Overview, 11.7, 11.15, 11.18, 11.22, Case Explorer, Export, About.

## 9. Kontrak data dan hasil

### 9.1 Skema log

Satu pandas DataFrame hasil konversi PM4Py dengan kolom:

| Kolom | Wajib | Arti |
|---|---|---|
| `case:concept:name` | Ya | Case ID |
| `concept:name` | Ya | Activity |
| `time:timestamp` | Ya | Timestamp event |
| `lifecycle:transition` | Opsional | `complete`, `schedule`, `start`, `ate_abort`, dll. |
| `org:resource` | Opsional | Resource |
| `_order` | Ya | Urutan baris asli event |

### 9.2 `AnalysisResult`

```python
@dataclass
class AnalysisResult:
    code: str
    title: str
    rule: str
    n_cases: int
    denominator: int
    percentage: float | None
    mean_cycle_days: float | None
    case_ids: list[str]
    evidence: pd.DataFrame | None = None
    notes: list[str] = field(default_factory=list)
    details: dict[str, Any] = field(default_factory=dict)
```

`details` dipakai untuk data terstruktur tambahan:

- 11.15: `details["complete_counts"] = {case_id: count}`
- 11.18: `details["resource_counts"] = {case_id: {resource: count}}`
- 11.22: `details["pairs"] = [(case_id, i, j), ...]`
- 11.7 A/B: `details["unit"] = "days"`, dll.

### 9.3 Skema evidence

Semua `evidence` memakai kolom yang sama:

| Kolom | Tipe | Arti |
|---|---|---|
| `case_id` | str | Case ID |
| `activity` | str | Activity |
| `timestamp` | datetime | Timestamp |
| `lifecycle` | str/None | Lifecycle |
| `resource` | str/None | Resource |
| `position` | int | Posisi event dalam trace (0-based) |
| `role` | str | `trigger`, `match`, `complete`, atau `context` |

### 9.4 `LogInfo` dan `ValidationReport`

```python
@dataclass
class LogInfo:
    file_name: str
    status: str
    n_cases: int
    n_events: int
    attributes: list[str]

@dataclass
class ValidationReport:
    is_valid: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    missing_required: list[str] = field(default_factory=list)
    missing_optional: list[str] = field(default_factory=list)
```

### 9.5 Fungsi publik

```python
load_xes(path, progress_cb=None) -> tuple[pd.DataFrame, LogInfo]
validate_log(df) -> ValidationReport
build_overview(df) -> OverviewStats
case_durations(df) -> pd.Series
mean_cycle_days(df, case_ids=None) -> float | None
filter_contains(df, activity) -> list[str]
filter_endpoint(df, activity) -> list[str]
get_complete_occurrences(df, activity) -> pd.DataFrame
run_abc(df) -> list[AnalysisResult]
run_de(df) -> list[AnalysisResult]
run_11_7(df) -> list[AnalysisResult]
run_11_15(df) -> AnalysisResult
run_11_18(df) -> AnalysisResult
run_11_22(df) -> AnalysisResult
get_case_events(df, case_id) -> pd.DataFrame
search_cases(case_ids, query) -> list[str]
case_memberships(df, case_id, results) -> list[str]
export_summary(results, path) -> None
export_cases(result, path, include_evidence=False) -> None
make_log(events) -> pd.DataFrame
```

## 10. Kebutuhan non-fungsional

| Kebutuhan | Target |
|---|---|
| Ukuran data | BPIC17 ±31.509 case, ±1,2 juta event |
| Impor | Selesai dalam waktu wajar di laptop; ada status/progress |
| Analisis | < 5 detik per latihan setelah log dimuat |
| GUI responsif | Operasi berat di worker thread, bukan UI thread |
| Memori | Wajar untuk laptop mahasiswa; gunakan dtype `category` bila perlu |
| Portabilitas | Windows minimal; PySide6 cross-platform |
| Reproducibility | Versi Python/PM4Py/pandas/PySide6 tampil di About dan requirements |
| Error handling | Pesan jelas dalam bahasa Indonesia |
| Tanpa hard-code | Semua jawaban dari log aktif |
| Tanpa notebook | Aplikasi final tidak membutuhkan notebook |

## 11. Kriteria penerimaan

1. Semua F01–F07 berjalan lewat aplikasi desktop pada BPIC17.
2. Delapan butir jawaban muncul dengan satuan dan definisi yang benar.
3. Output dapat direproduksi dengan impor ulang dan re-run.
4. Semua hasil filter bisa ditelusuri ke case ID dan evidence event.
5. Ada laporan pengujian yang membandingkan hasil dengan materi dan menjelaskan selisih.
6. Tidak ada angka statis yang dijadikan jawaban tanpa pemrosesan log.
7. `pytest` lulus.
8. Aplikasi jalan di komputer lain dengan `pip install -r requirements.txt` + `python main.py`.
9. Checklist Lampiran A terpenuhi.

## 12. Rubrik dan bobot internal 5 anggota

| Komponen rubrik | Bobot | Penanggung jawab |
|---|---|---|
| Import & overview | 10% | A1 |
| Exercise 11.7 A–C | 18% | A2 |
| Exercise 11.7 D–E | 12% | A3 |
| Exercise 11.15 | 15% | A4 |
| Exercise 11.18 | 15% | A5 |
| Exercise 11.22 | 10% | A1 |
| Case Explorer & ekspor | 10% | A3 (logika 8%) + A5 (GUI 2%) |
| Pengujian & dokumentasi | 10% | A2 2%, A4 4%, A5 4% |
| **Total** | **100%** | |

Bobot internal anggota:

| Anggota | Bobot |
|---|---|
| A1 | 20% |
| A2 | 20% |
| A3 | 20% |
| A4 | 19% |
| A5 | 21% |

> Bobot internal ini kesepakatan kelompok, bukan bobot resmi rubrik. A5 lebih tinggi karena memikul GUI, threading, integrasi, dan QA.

## 13. Deliverables

- Aplikasi desktop yang bisa dijalankan.
- `README.md`, `requirements.txt`, `pyproject.toml`.
- Source code modular di `src/bpic17/`.
- Unit test di `tests/`.
- Log sintetis untuk edge case.
- `docs/definisi_filter.md`, `docs/lifecycle_bpic17.md`, `docs/ui_flow.md`, `docs/perbandingan_hasil.md`, `docs/requirements_matrix.md`.
- `docs/laporan/laporan_tahap1.md` + kontribusi tiap anggota.
- Screenshot menu utama + jejak case 11.15, 11.18, 11.22.
- Rekaman/demo singkat.
- Catatan persetujuan dosen untuk kelompok 5 orang.

## 14. Risiko dan asumsi

| Risiko | Dampak | Mitigasi |
|---|---|---|
| PDF menulis 4 anggota, kelompok 5 | Administratif/nilai | Minta persetujuan dosen tertulis; catat di laporan |
| A5 bottleneck GUI | Jadwal | Scaffold + stub + panel generik; A5 mulai skeleton minggu 2 |
| File XES besar | Impor lambat/memori | Vectorized pandas, dtype category, progress/status |
| Disco tidak tersedia | Tahap eksplorasi | Fallback Celonis/ProM/pandas manual; aplikasi tidak bergantung Disco |
| Versi PM4Py berubah | Loader rusak | Pin versi setelah hari 0; tangani EventLog dan DataFrame |
| Evidence schema drift | GUI/exporter rusak | Kontrak + `test_contract.py` |
| Merge conflict | Integrasi lambat | Satu file satu owner; PR kecil; review rotasi |
| `src` path | `python main.py` gagal | Bootstrap `sys.path` + `pythonpath` pytest |
| 11.18 salah tafsir | Laporan salah | Complete-only = 3; 8 Disco dijelaskan karena lifecycle |

## 15. Timeline ringkas

| Minggu | Fokus |
|---|---|
| Hari 0–1 | Scaffold repo, kontrak, stub, tests/helpers, branches |
| Minggu 1 | Disco/eksplorasi + notebook prototipe + konfirmasi dosen |
| Minggu 2 | Modul inti: loader/overview (A1), 11.7 A–C (A2), 11.7 D–E (A3), 11.15 (A4), GUI skeleton (A5) |
| Minggu 3 | 11.18 (A5), 11.22 (A1), explorer/export (A3), unit test lengkap |
| Minggu 4 | Integrasi GUI, threading, semua panel |
| Minggu 5 | Validasi BPIC17, perbaikan bug, laporan, screenshot, demo |

## 16. Lampiran — nilai acuan

| Butir | Acuan materi | Catatan |
|---|---|---|
| 11.7 A | 31.509 case | |
| 11.7 B | 21,9 hari | |
| 11.7 C | 17.228 case; 18,1 hari | |
| 11.7 D | 3.720 case; 16,8 hari | |
| 11.7 E | 4.436 case; 23 hari | |
| 11.15 | 13 case (Celonis, complete-only) | Disco: 20 (termasuk non-complete) |
| 11.18 | 3 case (Celonis, complete-only) | Disco: 8 (termasuk non-complete) |
| 11.22 | Tidak ada angka acuan | Hitung dari data |

Angka acuan adalah pembanding, bukan nilai yang di-hard-code.
