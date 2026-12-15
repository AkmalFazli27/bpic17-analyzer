# Process Miner

Aplikasi desktop process mining umum (bergaya *Disco-like*) berbasis **Python**, **PySide6**, **PM4Py**, dan **Graphviz** untuk menganalisis berbagai event log `.xes` / `.xes.gz`. Aplikasi ini menyediakan alur analisis lengkap: impor dan pemetaan kolom log, statistik proses, eksplorasi *case* dan varian *trace*, *filtering* non-destruktif 6 mode, **Process Discovery** (**Alpha Miner** dan **Inductive Miner**), visualisasi **Petri net** interaktif, evaluasi **Soundness** serta empat metrik kualitas (**Fitness**, **Precision**, **Generalization**, **Simplicity**), hingga ekspor data ke CSV dan JSON.

---

## Anggota Kelompok 7

1. Khanza Qaila — `24060124120011`
2. Olivia Oktaviani — `24060124120050`
3. Muhammad Akmal Fazli Riyadi — `24060124130123`
4. Quinta Aurabiansyah — `24060124120016`
5. Anintya Abhi Wiryateja — `24060124130053`

---

## Fitur & Fungsi Utama Aplikasi

| Menu / Modul | Fungsi Utama |
| :--- | :--- |
| **Dataset** | Impor berkas `.xes` / `.xes.gz` secara asinkron, ringkasan 6 metrik log (nama file, total case, total event, jumlah aktivitas, atribut, rentang waktu), inspeksi daftar atribut beserta tipe datanya, serta deteksi & koreksi pemetaan 3 kolom wajib (`Case ID`, `Aktivitas`, `Timestamp`). |
| **Filter** *(Sidebar di bawah Dataset & Filter Drawer)* | Pipeline filter non-destruktif yang dapat ditumpuk untuk menyaring log aktif berdasarkan 6 jenis: **Attribute**, **Timeframe**, **Performance** (durasi & jumlah event), **Endpoints** (aktivitas awal/akhir), **Follower** (directly/eventually follows), dan **Variation**, lengkap dengan pratinjau log terfilter dan audit *step-by-step*. |
| **Statistik** | Dashboard ringkasan proses pada log aktif: distribusi frekuensi aktivitas, rata-rata *cycle time* (hari), grafik batang aktivitas, dan tabel durasi per *case*. |
| **Case** *(Case Explorer)* | Pencarian dan penelusuran daftar *case*, ringkasan atribut *case* terpilih (jumlah event, durasi *case*, aktivitas awal, aktivitas akhir, jumlah *resource* unik), serta linimasa (*timeline*) urutan event secara kronologis. |
| **Varian** | Ekstraksi dan pemeringkatan pola urutan aktivitas (*trace variants*), lengkap dengan tab **Visual Flow** (`Mulai → ... → Selesai`), **Daftar Langkah**, dan tombol **Lihat Trace Case** untuk membuka *trace* case terpilih di halaman **Case**. |
| **Process Discovery** | Membangun model proses (**Petri Net**) dari log aktif menggunakan **Alpha Miner** (parameter default) dan **Inductive Miner** (dengan pengaturan `noise_threshold` `0.00` – `1.00`). |
| **Visualisasi Petri Net** | Kanvas interaktif berbasis SVG dengan kontrol *zoom* (`+`/`-`/scroll), *pan* (drag), `Fit`, `100%`, ringkasan *Initial/Final Marking* & struktur net (*place*, *transition*, *arc*), legenda simbol, serta ekspor gambar ke **SVG** dan **PNG**. |
| **Evaluasi Kualitas & Catatan Eksekusi** | Pemeriksaan **Soundness** (WOFLAN di *subprocess* dengan batas waktu 15 detik + detail diagnostik) serta perhitungan empat metrik kualitas (**Fitness**, **Precision**, **Generalization**, **Simplicity**) dengan penanganan error `N/A` per metrik. Klik baris pada **Catatan Eksekusi** untuk melihat detail lengkap, atau ekspor ke **JSON** / **CSV**. |
| **Export** | Mengekspor **Event Log Aktif** (termasuk efek filter yang sedang diterapkan), **Statistik Proses** (distribusi aktivitas atau durasi per *case*), dan **Daftar Varian Trace** ke format CSV (`UTF-8 BOM`). |
| **Tema & Bantuan (About)** | Mendukung mode tampilan terang/gelap (*Light/Dark Theme*) dari *top bar* maupun menu `Tampilan`, serta halaman **About** untuk memeriksa versi lingkungan Python, PySide6, pandas, dan PM4Py. |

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

## Panduan Penggunaan

### 1. Mengimpor Dataset & Pemetaan Kolom
- Letakkan berkas `.xes` atau `.xes.gz` di folder `datasets/` atau `data/` (misalnya [Sepsis Cases - Event Log](https://doi.org/10.4121/uuid:915d2bfb-7e84-49ad-a286-dc35f063a460) atau event log XES lainnya).
- Buka menu **Dataset** di sidebar kiri, klik **Impor Dataset…**, lalu pilih berkas `.xes` atau `.xes.gz`.
- Aplikasi otomatis mendeteksi kunci XES standar (`case:concept:name`, `concept:name`, `time:timestamp`). Jika dataset memakai nama kolom berbeda, sesuaikan pada dialog pemetaan atau klik **Koreksi Pemetaan Kolom…** pada kartu **Status & Metadata**.

### 2. Eksplorasi Statistik, Case, Varian, dan Filter
- Buka **Statistik**, **Case**, atau **Varian** di grup **ANALISIS** untuk memeriksa distribusi aktivitas, durasi per *case*, detail *trace*, dan variasi alur proses.
- Klik tombol **Filter** di kanan atas (*top bar*) untuk membuka laci filter cepat, atau masuk ke halaman **Filter** untuk mengelola kombinasi filter aktif. Semua metrik di aplikasi dihitung dari log aktif setelah filter diterapkan.

### 3. Menjalankan Process Discovery & Evaluasi Kualitas
1. Buka menu **Process Discovery** di sidebar kiri.
2. Pada panel **Konfigurasi & Eksekusi Discovery**, pilih algoritma:
   - **Alpha Miner:** memakai parameter *default* PM4Py.
   - **Inductive Miner:** atur parameter `noise_threshold` (`0.00` – `1.00`, nilai `0.00` adalah baseline tanpa penyaringan *noise*).
3. Atur opsi evaluasi kualitas sesuai kebutuhan:
   - **Hitung Soundness (batas 15 detik):** aktif secara *default*; pemeriksaan WOFLAN dijalankan di *subprocess* dengan batas maksimal 15 detik agar model kompleks tidak membuat UI menunggu terlalu lama.
   - **Hitung Precision:** aktif secara *default*; matikan jika ingin eksplorasi cepat pada log dengan variasi tinggi.
4. Klik **Jalankan Discovery**.
   - Model Petri net langsung tampil begitu tahap *discovery* selesai, sementara perhitungan soundness dan metrik kualitas berjalan asinkron di latar belakang.
   - Hasil **Alpha Miner** dan **Inductive Miner** disimpan terpisah di tab masing-masing. Jika dataset, pemetaan kolom, atau filter diubah, hasil model lama otomatis dibersihkan agar tidak menampilkan hasil basi.
5. Gulir ke bagian bawah halaman untuk melihat **Catatan Eksekusi** dan mengekspor riwayat eksperimen ke **JSON** atau **CSV**.

### 4. Mengekspor Data Log, Statistik, & Varian
- Buka menu **Export** di sidebar kiri untuk menyimpan **Event Log Aktif**, **Distribusi Aktivitas**, **Durasi per Case**, atau **Daftar Varian Trace** ke berkas CSV siap olah di spreadsheet.

---

## Menjalankan Test

```powershell
# seluruh test (termasuk test dataset besar bertanda slow)
.\.venv\Scripts\python.exe -m pytest -p no:faulthandler -q

# test cepat tanpa dataset besar
.\.venv\Scripts\python.exe -m pytest -p no:faulthandler -q -m "not slow"

# hanya integration test bertanda slow
.\.venv\Scripts\python.exe -m pytest -p no:faulthandler -q -m slow
```

Tes dataset besar otomatis dilewati bila berkas `.xes` / `.xes.gz` belum tersedia di `datasets/` atau `data/`. Tes render yang memerlukan Graphviz juga dilewati bila `dot` belum tersedia di `PATH`. Penjelasan organisasi tes ada di [`tests/README.md`](tests/README.md).

---

## Struktur Folder

```text
src/bpic17/
  config.py, models.py       konfigurasi kolom standar dan kontrak data
  core/                      pemetaan kolom, loader XES, overview, dan perhitungan durasi
  mining/                    preprocess, discovery (Alpha & Inductive), render SVG, quality & soundness
  filters/                   pipeline 6 mode filter dan manajemen state filter aktif
  explorer/                  detail case dan pencarian trace
  export/                    utilitas ekspor CSV
  gui/                       aplikasi desktop PySide6 (panels, widgets, state, workers, theme)
  analysis/                  modul analisis tambahan
  utils/                     utilitas umum
tests/                       unit test sintetis & integration test
scripts/                     skrip analisis/validasi pendukung
docs/                        dokumentasi dan catatan pengembangan
data/                        dokumentasi dataset dan log sintetis
datasets/                    berkas dataset asli (diabaikan Git)
exports/                     hasil ekspor lokal (diabaikan Git)
main.py                      entry point aplikasi GUI
```

## Aturan Teknis Utama

- Semua metrik dan ringkasan dihitung langsung dari event log yang dimuat pengguna (tanpa *hard-code*).
- Urutan event distandardisasi berdasarkan `(case:concept:name, time:timestamp, _order)`.
- Pekerjaan berat (impor, *discovery*, render SVG, evaluasi kualitas) dijalankan di *worker thread* agar UI tetap responsif.
- Kegagalan evaluasi metrik ditampilkan sebagai `N/A` beserta penyebabnya, bukan angka `0`.
