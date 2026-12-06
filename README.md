# Process Miner

Aplikasi desktop berbasis **Python**, **PySide6**, **PM4Py**, dan **Graphviz** untuk mengimpor event log `.xes` / `.xes.gz`, memeriksa atribut dan statistik, memfilter case atau event, menjalankan studi kasus BPIC17 (Exercise 11.7 A–E, 11.15, 11.18, dan 11.22), serta melakukan **Process Discovery** (**Alpha Miner** dan **Inductive Miner**), visualisasi **Petri net** interaktif, dan evaluasi **Soundness** serta empat metrik kualitas (**Fitness**, **Precision**, **Generalization**, **Simplicity**).

---

## Anggota Kelompok 7

1. Khanza Qaila — `24060124120011`
2. Olivia Oktaviani — `24060124120050`
3. Muhammad Akmal Fazli Riyadi — `24060124130123`
4. Quinta Aurabiansyah — `24060124120016`
5. Anintya Abhi Wiryateja — `24060124130053`

---

## Instalasi (Windows PowerShell)

1. **Siapkan Python** (`>= 3.11`, direkomendasikan Python 3.12 / 3.14 x64) dari [Python untuk Windows](https://www.python.org/downloads/windows/).
2. **Pasang Graphviz** (wajib untuk merender gambar Petri net) dari [Graphviz](https://graphviz.org/download/#windows).
   - Saat instalasi, pilih opsi menambahkan Graphviz ke `PATH`.
   - Jika terlewat, tambahkan folder `bin` Graphviz ke `Path` pada *Environment Variables*, lalu buka PowerShell baru dan pastikan perintah berikut berjalan:
     ```powershell
     dot -V
     ```
3. **Buat virtual environment, pasang dependensi, dan jalankan aplikasi:**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   .\.venv\Scripts\python.exe main.py
   ```
   *(Jika menggunakan `py` launcher: ganti `python` di baris pertama dengan `py -3.14` atau versi Python yang terpasang.)*

---

## Tutorial Penggunaan Aplikasi

### 1. Menyiapkan & Mengimpor Dataset (F08)
- Anda dapat meletakkan berkas `.xes` atau `.xes.gz` di folder `datasets/` atau `data/` (misalnya [Sepsis Cases - Event Log](https://doi.org/10.4121/uuid:915d2bfb-7e84-49ad-a286-dc35f063a460) atau [BPI Challenge 2017](data/README.md)).
- Buka menu **Dataset** di sidebar kiri, lalu klik **Impor Dataset…** dan pilih berkas `.xes` atau `.xes.gz`.
- Setelah impor selesai di latar belakang, periksa:
  - **6 kartu ringkasan:** Nama File, Total Case, Total Event, Aktivitas, Atribut, dan Rentang Waktu.
  - **Tabel Atribut Terdeteksi:** gunakan kotak pencarian untuk memeriksa atribut dan tipe datanya.
  - **Pemetaan Kolom:** aplikasi otomatis mendeteksi kunci XES standar (`case:concept:name`, `concept:name`, `time:timestamp`). Jika berkas memakai nama kolom berbeda, pilih kolom sumber pada dialog yang muncul atau klik **Koreksi Pemetaan Kolom…** pada kartu **Status & Metadata**.

### 2. Filter & Eksplorasi Log (Opsional)
- Klik tombol **Filter** di kanan atas (*top bar*) atau buka halaman **Filter** untuk menyaring log aktif berdasarkan atribut, rentang waktu, durasi, titik awal/akhir, *follower*, atau varian.
- Halaman **Statistik**, **Case**, **Varian**, dan grup **Studi Kasus BPIC17** (Exercise 11.7, 11.15, 11.18, 11.22) selalu menghitung hasil dari log dan filter yang sedang aktif.

### 3. Menjalankan Process Discovery (F09)
1. Buka menu **Process Discovery** di sidebar kiri.
2. Pada panel **Konfigurasi & Eksekusi Discovery**, pilih algoritma:
   - **Alpha Miner:** memakai parameter *default* PM4Py.
   - **Inductive Miner:** atur parameter `noise_threshold` (`0.00` – `1.00`, nilai `0.00` adalah baseline tanpa penyaringan *noise*).
3. Atur opsi evaluasi kualitas sesuai kebutuhan:
   - **Hitung Soundness (batas 15 detik):** aktif secara *default*; pemeriksaan WOFLAN dijalankan di *subprocess* dengan batas maksimal 15 detik agar model kompleks tidak membuat UI menunggu terlalu lama.
   - **Hitung Precision:** aktif secara *default*; matikan jika ingin eksplorasi cepat (~beberapa detik) pada log dengan variasi tinggi seperti Sepsis.
4. Klik **Jalankan Discovery**.
   - Model Petri net akan langsung tampil begitu tahap *discovery* selesai, sementara perhitungan soundness dan metrik kualitas berjalan asinkron di latar belakang.
   - Hasil **Alpha Miner** dan **Inductive Miner** disimpan terpisah di tab masing-masing. Jika dataset, pemetaan kolom, atau filter diubah, hasil model lama otomatis dibersihkan agar tidak ada hasil basi.

### 4. Visualisasi Petri Net & Ekspor Gambar (F10)
- Pada kanvas **Visualisasi Petri Net**, gunakan roda mouse atau tombol **`+`** / **`-`** untuk *zoom*, *drag* untuk menggeser kanvas, **`Fit`** untuk menyesuaikan seluruh graf ke layar, dan **`100%`** untuk ukuran asli.
- Di bawah kanvas tersedia ringkasan **Initial Marking**, **Final Marking**, **Struktur Net** (jumlah *place*, *transition*, *arc*), serta **Legenda Simbol Petri Net**.
- Klik **Ekspor SVG** atau **Ekspor PNG** untuk menyimpan diagram ke berkas gambar.

### 5. Evaluasi Kualitas Model & Catatan Eksekusi (F11–F12)
- Kartu **Kualitas Model** menampilkan status **Soundness** (`Sound`, `Not Sound`, atau `N/A` lengkap dengan tombol **Detail** diagnostik) serta empat metrik: **Fitness**, **Precision**, **Generalization**, dan **Simplicity**.
- Jika satu metrik gagal dihitung atau melewati batas waktu, hanya metrik tersebut yang berstatus `N/A` beserta alasannya—metrik lain yang valid tetap ditampilkan.
- Gulir ke bagian bawah halaman untuk melihat tabel **Catatan Eksekusi** yang merekam riwayat tiap eksekusi (dataset, filter, jumlah case/event, algoritma, parameter, versi PM4Py, waktu *discovery*, dan hasil metrik). Klik **Ekspor JSON…** atau **Ekspor CSV…** untuk menyimpan laporan eksperimen.

---

## Menjalankan Test

```powershell
# seluruh test (termasuk test dataset BPIC17 & Sepsis bertanda slow)
.\.venv\Scripts\python.exe -m pytest -q

# test cepat tanpa dataset besar
.\.venv\Scripts\python.exe -m pytest -q -m "not slow"

# hanya integration test bertanda slow
.\.venv\Scripts\python.exe -m pytest -q -m slow
```

Tes dataset besar otomatis dilewati bila berkas `.xes` / `.xes.gz` belum tersedia di `datasets/` atau `data/`. Tes render yang memerlukan Graphviz juga dilewati bila `dot` belum tersedia di `PATH`. Penjelasan organisasi tes ada di [`tests/README.md`](tests/README.md).

---

## Struktur Folder

```text
src/bpic17/
  config.py, models.py       konfigurasi kolom dan kontrak data
  core/                      pemetaan kolom, loader XES, overview, durasi, dan filter
  mining/                    preprocess, discovery (Alpha & Inductive), render SVG, quality & soundness
  analysis/                  analisis Exercise 11.7, 11.15, 11.18, 11.22
  filters/                   pipeline dan state filter aktif
  explorer/                  detail case, pencarian, membership
  export/                    ekspor CSV ringkasan dan case
  gui/                       aplikasi desktop PySide6 (panels, widgets, state, workers)
  utils/                     utilitas umum
tests/                       unit test sintetis & integration test (BPIC17 / Sepsis)
scripts/                     skrip analisis/validasi pendukung
docs/                        dokumentasi, catatan revisi, rencana, dan naskah demo
data/                        dokumentasi dataset dan log sintetis
datasets/                    berkas dataset asli (diabaikan Git)
exports/                     hasil ekspor lokal (diabaikan Git)
main.py                      entry point aplikasi GUI
```

## Aturan Teknis Utama

- Semua metrik dan ringkasan dihitung langsung dari log yang dimuat pengguna (tanpa *hard-code*).
- Urutan event distandardisasi berdasarkan `(case:concept:name, time:timestamp, _order)`.
- Pekerjaan berat (impor, *discovery*, render SVG, evaluasi kualitas) dijalankan di *worker thread* agar UI tetap responsif.
- Kegagalan evaluasi metrik ditampilkan sebagai `N/A` beserta penyebabnya, bukan angka `0`.
