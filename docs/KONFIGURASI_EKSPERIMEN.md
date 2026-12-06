# Konfigurasi Eksperimen — Process Discovery pada Sepsis Cases

Dokumen ini mencatat spesifikasi dataset, pemetaan kolom, prapemrosesan, parameter algoritma, fungsi evaluasi kualitas PM4Py, lingkungan perangkat lunak, serta langkah reproduksi eksperimen melalui aplikasi GUI **Process Miner**.

---

## 1. Spesifikasi Dataset

| Komponen | Nilai / Ketentuan |
|---|---|
| Nama Dataset | **Sepsis Cases — Event Log** |
| Sumber Resmi | 4TU.ResearchData (`doi:10.4121/uuid:915d2bfb-7e84-49ad-a286-dc35f063a460`) |
| Format Berkas | `.xes.gz` atau `.xes` (aplikasi mendukung keduanya secara langsung lewat menu **Dataset → Impor Dataset...**) |
| Cakupan Baseline | **Seluruh log (100% case tanpa filter)** |
| Jumlah Case (Log Penuh) | `1.050` case (diverifikasi otomatis oleh loader saat impor; dicatat ulang pada setiap baris `Catatan Eksekusi`) |
| Jumlah Event (Log Penuh) | `15.214` event |
| Jumlah Atribut Sumber | `33` atribut |

### Ketentuan Bila Menggunakan Subset Case (Fallback Kendala Komputasi)
- Utamakan eksekusi pada **seluruh Sepsis Log** tanpa penyaringan.
- Apabila salah satu eksperimen tidak dapat selesai pada log penuh (misalnya batas waktu atau memori saat replay), kendala wajib dilaporkan secara eksplisit.
- Jika subset berbasis case digunakan sebagai pengganti, subset tersebut **wajib diberi label jelas** pada laporan dan **wajib identik (memiliki `data_signature` yang sama)** untuk kedua algoritma (Alpha Miner dan Inductive Miner).

---

## 2. Pemetaan Kolom, Urutan Event, dan Filter

| Pengaturan | Konfigurasi Baseline |
|---|---|
| Kolom Case ID (`case_id`) | `case:concept:name` |
| Kolom Aktivitas (`activity`) | `concept:name` |
| Kolom Waktu (`timestamp`) | `time:timestamp` (dinormalisasi ke UTC) |
| Aturan Pengurutan Event | Stabil berdasarkan `(case:concept:name, time:timestamp, _order)` — menjaga urutan asli berkas XES ketika dua event memiliki timestamp identik |
| Konversi EventLog | Satu kali melalui `bpic17.mining.preprocess.prepare_log(df, mapping)` -> objek `EventLog` yang sama dipakai oleh Alpha Miner, Inductive Miner, dan keempat fungsi metrik |
| Penanda Integritas (`data_signature`) | Hash SHA-256 atas pemetaan kolom, jumlah case/event, dan isi kolom `(case_id, activity, timestamp)` |
| Filter Aktif (Baseline) | **Tanpa filter** (`is_filtered = False`, `active_filters = []`) |

---

## 3. Konfigurasi Algoritma Process Discovery (F09)

Kedua model dieksekusi satu per satu pada halaman **Process Discovery** menggunakan `PreparedLog` yang identik:

| Algoritma | Fungsi PM4Py | Parameter Baseline | Pengukuran Waktu (`discovery_seconds`) |
|---|---|---|---|
| **Alpha Miner** | `pm4py.discover_petri_net_alpha(log)` | Default PM4Py (`{}`) | Diukur dengan `time.perf_counter()` hanya di sekitar pemanggilan `discover_petri_net_alpha` (tanpa impor XES, konversi log, evaluasi metrik, atau render SVG) |
| **Inductive Miner** | `pm4py.discover_petri_net_inductive(log, noise_threshold=0.0)` | `noise_threshold = 0.0` | Diukur dengan `time.perf_counter()` hanya di sekitar pemanggilan `discover_petri_net_inductive` (tanpa impor XES, konversi log, evaluasi metrik, atau render SVG) |

---

## 4. Konfigurasi Pemeriksaan Soundness & Metrik Kualitas (F11 & F12)

Seluruh evaluasi menggunakan fungsi bawaan PM4Py dengan **parameter default** tanpa *tuning* atau rumus buatan sendiri:

| Dimensi | Fungsi PM4Py | Cara Pembacaan Nilai | Penanganan Gagal |
|---|---|---|---|
| **Soundness** | `pm4py.check_soundness(net, im, fm)` | Mengambil elemen pertama dari tuple `(is_sound: bool, diagnostics: dict)` -> ditampilkan sebagai `Sound` (`True`) atau `Not Sound` (`False`); rincian `diagnostics` tersedia di tombol **Detail** | `N/A` beserta alasan (bukan `False` atau `0`) |
| **Fitness** | `pm4py.fitness_token_based_replay(log, net, im, fm)` | Mengambil kunci `raw["log_fitness"]` dari dictionary keluaran | `N/A` beserta alasan (bukan `0`) |
| **Precision** | `pm4py.precision_token_based_replay(log, net, im, fm)` | Nilai `float` langsung dari keluaran fungsi | `N/A` beserta alasan (bukan `0`) |
| **Generalization** | `pm4py.generalization_tbr(log, net, im, fm)` | Nilai `float` langsung dari keluaran fungsi | `N/A` beserta alasan (bukan `0`) |
| **Simplicity** | `pm4py.simplicity_petri_net(net, im, fm)` | Nilai `float` langsung dari keluaran fungsi (varian default `'arc_degree'`) | `N/A` beserta alasan (bukan `0`) |

---

## 5. Lingkungan Eksekusi

| Komponen | Versi Acuan Repositori | Catatan Pencatatan Otomatis |
|---|---|---|
| Sistem Operasi | Windows 10/11 x64 | Mendukung eksekusi desktop dan pengujian headless (`QT_QPA_PLATFORM=offscreen`) |
| Python | `>= 3.11` (diuji pada Python `3.12`) | — |
| PM4Py | `2.7.23.13` (`requirements.txt` / `pyproject.toml`) | Versi aktual `pm4py.__version__` saat eksekusi dicatat otomatis ke setiap baris `Catatan Eksekusi` |
| pandas | `2.3.3` / `3.x` | — |
| PySide6-Essentials | `6.12.0` | — |
| Graphviz (`dot`) | Graphviz x64 pada `PATH` | Diperiksa lewat `check_graphviz()`; hanya diperlukan untuk render visual SVG/PNG, tidak memengaruhi angka discovery maupun metrik |

---

## 6. Prosedur Menjalankan Ulang Eksperimen dari GUI

1. Jalankan aplikasi:
   ```powershell
   .\.venv\Scripts\python.exe main.py
   ```
2. Pada halaman **Dataset**, klik **Impor Dataset...**, lalu pilih berkas `Sepsis Cases - Event Log.xes.gz` (atau `.xes`).
3. Pastikan ringkasan menampilkan `1,050` Total Case, `15,214` Total Event, pemetaan kolom standar (`case:concept:name`, `concept:name`, `time:timestamp`), serta indikator top bar menunjukkan **Filter** tanpa badge aktif (`Tanpa filter`).
4. Buka menu **Process Discovery** di sidebar kelompok **ANALISIS**.
5. Pilih algoritma **Alpha Miner** (parameter default), lalu klik **Jalankan Discovery**. Tunggu hingga Petri net, Initial/Final Marking, Soundness, dan keempat metrik selesai tampil pada tab **Alpha** serta baris `No = 1` tercatat di tabel **Catatan Eksekusi**.
6. Pilih algoritma **Inductive Miner**, pastikan `noise_threshold` bernilai `0.00`, lalu klik **Jalankan Discovery**. Tunggu hingga hasil tampil pada tab **Inductive** serta baris `No = 2` tercatat di tabel **Catatan Eksekusi**.
7. Periksa bahwa kedua baris di **Catatan Eksekusi** memiliki `Case`, `Event`, `Filter`, dan `data_signature` (pada berkas ekspor) yang identik.
8. Klik **Ekspor JSON...** dan **Ekspor CSV...** pada bagian **Catatan Eksekusi** untuk menyimpan artefak resmi eksperimen (misalnya ke folder `exports/`, yang diabaikan oleh Git). Salin nilai dari berkas ekspor tersebut ke tabel di `docs/HASIL_DAN_INTERPRETASI.md`.
