# Panduan Lengkap Process Miner, Dataset Sepsis, dan Algoritma Discovery

Dokumen ini menjelaskan seluruh fitur aplikasi **Process Miner**, karakteristik dataset **Sepsis Cases**, serta konsep **Petri Net**, **Alpha Miner**, **Inductive Miner**, dan metrik evaluasi kualitas model.

---

## 1. Mengenal Dataset Sepsis (`Sepsis Cases - Event Log.xes`)

**Sepsis Cases** adalah *event log* klinis nyata dari sebuah rumah sakit yang merekam perjalanan penanganan pasien terduga sepsis dari saat masuk Instalasi Gawat Darurat (IGD/ER) hingga pasien pulang atau dirujuk.

### Ringkasan Kuantitatif
- **Total Case (Pasien):** `1.050` case
- **Total Event:** `15.214` event
- **Aktivitas Unik:** `16` aktivitas
- **Varian Trace Unik:** `846` varian (variasi sangat tinggi: mayoritas pasien memiliki kombinasi urutan tindakan yang berbeda-beda)

### Arti Aktivitas pada Log Sepsis
| Kategori | Aktivitas | Makna Klinis / Operasional |
| :--- | :--- | :--- |
| **Triase IGD** | `ER Registration` | Pendaftaran awal pasien di Instalasi Gawat Darurat. |
| | `ER Triage` | Pemeriksaan tingkat kegawatdaruratan umum pasien. |
| | `ER Sepsis Triage` | Skrining khusus gejala sepsis (SIRS/infeksi). |
| **Tes Laboratorium** | `Leucocytes` | Pemeriksaan jumlah sel darah putih (sering diulang berkala). |
| | `CRP` | Pemeriksaan *C-Reactive Protein* sebagai penanda inflamasi/infeksi (sering diulang). |
| | `LacticAcid` | Pemeriksaan kadar asam laktat untuk mendeteksi sepsis berat. |
| **Tindakan Terapi** | `IV Liquid` | Pemberian cairan infus intravena. |
| | `IV Antibiotics` | Pemberian antibiotik intravena. |
| **Rawat Inap** | `Admission NC` | Pasien dirawat di bangsal perawatan normal (*Normal Care*). |
| | `Admission IC` | Pasien dirawat di ruang perawatan intensif (*Intensive Care*). |
| **Kepulangan & Tindak Lanjut** | `Release A` – `Release E` | Pasien dipulangkan dengan berbagai status/kode kepulangan rumah sakit. |
| | `Return ER` | Pasien kembali lagi ke IGD setelah sebelumnya dipulangkan. |

### Mengapa Log Sepsis Menantang untuk Process Mining?
1. **Banyak Pengulangan (*Short Loops*):** Tes `Leucocytes` dan `CRP` sering dilakukan berulang-ulang pada pasien yang sama sehingga memunculkan *self-loop* dan *length-2 loop*.
2. **Banyak Langkah Opsional (*Skips*):** Tidak semua pasien mendapat `IV Antibiotics`, `LacticAcid`, atau `Admission IC`.
3. **Variasi Sangat Tinggi:** Dari `1.050` pasien terdapat `846` varian urutan yang berbeda; varian terbanyak (`#1`) hanya mencakup sekitar `3,33%` kasus.

---

## 2. Fungsi Semua Fitur di Aplikasi Process Miner

Aplikasi ini dirancang sebagai alat *process mining* umum (*Disco-like*) yang seluruh perhitungannya mengikuti dataset dan filter yang sedang aktif.

### A. Dataset (`/ DATA -> Dataset`)
1. **Impor Dataset (`.xes` / `.xes.gz`):** Memuat file log secara asinkron di latar belakang dengan *progress bar* agar UI tidak macet.
2. **6 Kartu Ringkasan:** Menampilkan *Nama File*, *Total Case*, *Total Event*, *Aktivitas*, *Atribut*, dan *Rentang Waktu* log.
3. **Atribut Terdeteksi:** Daftar seluruh kolom yang ada di file XES beserta tipe datanya, lengkap dengan kotak pencarian.
4. **Status & Pemetaan Kolom XES:**
   - Aplikasi otomatis mendeteksi **3 kolom wajib** (*Case ID* = `case:concept:name`, *Aktivitas* = `concept:name`, *Timestamp* = `time:timestamp`).
   - Tombol **Koreksi Pemetaan Kolom...** dipakai **hanya** jika Anda mengimpor dataset non-standar yang nama kolomnya berbeda. Atribut lain seperti `org:resource`, `org:group`, atau `lifecycle:transition` tetap dimuat otomatis.

### B. Statistik Proses (`/ ANALISIS -> Statistik`)
- Menampilkan **Total Case**, **Total Event**, **Rata-rata Cycle Time (hari)**, dan **Rentang Waktu Log**.
- **Visualisasi Grafik:** Grafik batang frekuensi aktivitas teratas dan histogram distribusi durasi case.
- **Rincian Proses:** Tabel **Frekuensi Aktivitas** dan **Durasi Case** yang dapat diurutkan (*sortable*).

### C. Case Explorer (`/ ANALISIS -> Case`)
- **Daftar Case (kiri):** Menampilkan semua Case ID dengan fitur pencarian cepat.
- **Ringkasan Case (kanan atas):** Menampilkan *Jumlah Event*, *Durasi Case*, *Aktivitas Awal*, *Aktivitas Akhir*, dan *Resource Unik* untuk case yang dipilih.
- **Trace Case (kanan bawah):** Menampilkan seluruh urutan event milik satu pasien secara kronologis berdasarkan `(time:timestamp, _order)`.

### D. Varian (`/ ANALISIS -> Varian`)
- Mengelompokkan seluruh *case* yang memiliki urutan aktivitas persis sama menjadi satu **Varian** yang diurutkan dari frekuensi tertinggi.
- **Detail Varian:**
  - **Tab Visual Flow:** Menampilkan urutan aktivitas varian tersebut sebagai diagram alur langkah demi langkah (`Mulai → 1. Aktivitas → 2. Aktivitas → ... → Selesai`). *Catatan: di halaman Varian, alur selalu berbentuk satu jalur lurus karena merepresentasikan satu pola urutan spesifik (tidak bercabang). Percabangan seluruh populasi baru terlihat pada Petri Net di halaman Process Discovery.*
  - **Tab Daftar Langkah:** Menampilkan daftar bernomor aktivitas pada varian terpilih.
  - **Contoh Case ID + Tombol Lihat Trace Case:** Klik dua kali salah satu Case ID (atau klik tombol **Lihat Trace Case**) untuk langsung membuka detail trace case tersebut di halaman **Case**.

### E. Filter (`Tombol Filter di Top Bar` / `Halaman Filter`)
Menyediakan **6 mode filter non-destruktif** yang bisa digabung berurutan (*pipeline* logika `AND`):
1. **Rentang Waktu:** Menyaring case/event pada periode tanggal tertentu.
2. **Aktivitas:** Menyertakan atau mengecualikan aktivitas tertentu.
3. **Resource:** Menyaring berdasarkan petugas/grup pelaksana (`org:resource` / `org:group`).
4. **Durasi Case:** Menyaring case dengan durasi minimum/maksimum tertentu.
5. **Endpoint (Aktivitas Awal/Akhir):** Menyaring case yang dimulai atau diakhiri aktivitas tertentu (misal hanya pasien yang berakhir `Release A` atau `Admission IC`).
6. **Varian:** Menyaring hanya varian tertentu atau *Top-N* varian terbanyak.

> **Penting:** Setiap perubahan filter otomatis memperbarui halaman **Statistik**, **Case**, **Varian**, dan **Export**, serta membersihkan model *Process Discovery* lama agar tidak menampilkan hasil basi.

### F. Process Discovery (`/ ANALISIS -> Process Discovery`)
- Membangun model proses (**Petri Net**) dari log aktif menggunakan **Alpha Miner** atau **Inductive Miner** (dengan pengaturan `noise_threshold` `0.00` – `1.00`).
- **Kanvas Visualisasi Petri Net:** Mendukung *zoom* (`+`/`-`/scroll mouse), *pan* (drag), `Fit`, `100%`, ringkasan *Initial/Final Marking*, struktur net (*place*, *transition*, *arc*), serta ekspor gambar ke **SVG** dan **PNG**.
- **Opsi Evaluasi Kualitas:**
  - **Hitung Soundness (batas 15 detik):** Berjalan di *subprocess* terpisah agar UI tetap responsif pada model yang kompleks.
  - **Hitung Precision:** Dapat dimatikan sementara jika ingin eksplorasi cepat.
- **Catatan Eksekusi:** Mencatat riwayat seluruh eksekusi (waktu, dataset, filter aktif, jumlah case/event, algoritma, parameter, versi PM4Py, waktu discovery, soundness, 4 metrik kualitas, dan alasan `N/A`) yang dapat diekspor ke **JSON** atau **CSV**.

### G. Export Data (`/ LAINNYA -> Export`)
Mengekspor langsung ke format **CSV (UTF-8 BOM)** untuk:
1. **Event Log Aktif** (termasuk efek filter yang sedang diterapkan).
2. **Statistik Proses** (*Distribusi Aktivitas* atau *Durasi per Case*).
3. **Daftar Varian Trace**.

### H. Tema & About
- Ikon bulan/matahari di kanan atas mengganti tema **Terang (Light)** dan **Gelap (Dark)**.
- Halaman **About** menampilkan informasi versi Python, PySide6, pandas, PM4Py, serta ringkasan kemampuan aplikasi.

---

## 3. Memahami Petri Net, Alpha Miner, dan Inductive Miner

### A. Apa itu Petri Net?
**Petri Net** adalah representasi grafis matematis untuk memodelkan alur proses yang memiliki urutan, percabangan (*XOR*), paralelisme (*AND*), dan perulangan (*Loop*).

Komponen utamanya:
- **Place (`○` Lingkaran):** Merepresentasikan kondisi/keadaan (*state*) sebelum atau sesudah suatu aktivitas berjalan. Di awal proses terdapat *Initial Marking* (biasanya `source`), dan di akhir terdapat *Final Marking* (`sink`).
- **Transition (`□` Kotak Putih/Berlabel):** Merepresentasikan aktivitas nyata dalam event log (misalnya `ER Registration`, `CRP`).
- **Silent Transition (`■` Kotak Hitam/Gelap, $\tau$):** Transisi tanpa nama aktivitas yang berfungsi mengatur kontrol alur (melompati langkah opsional / *skip*, atau kembali mengulang / *loop*) tanpa memunculkan event baru di log.
- **Arc (`→` Panah):** Menghubungkan *place* ke *transition* atau *transition* ke *place* untuk menunjukkan arah aliran *token*.

---

### B. Alpha Miner
**Cara Kerja:**
Alpha Miner bekerja dengan membaca relasi urutan langsung (*direct-follows*, $a > b$) antar aktivitas di event log, lalu mengelompokkannya menjadi:
- **Causal ($a \rightarrow b$):** $a$ diikuti $b$, tetapi $b$ tidak pernah diikuti $a$.
- **Parallel ($a \parallel b$):** $a$ dapat diikuti $b$ dan $b$ dapat diikuti $a$.
- **Choice ($a \# b$):** $a$ dan $b$ tidak pernah saling mengikuti secara langsung.

Dari relasi tersebut, Alpha Miner membentuk *place* dan *arc* secara langsung tanpa membangun struktur pohon proses.

**Kelebihan:**
- Sangat cepat secara komputasi.
- Mudah dipahami secara konseptual sebagai algoritma dasar *process discovery*.

**Kelemahan (terutama pada log seperti Sepsis):**
- **Tidak mengenal *silent transition* ($\tau$):** Kesulitan memodelkan aktivitas opsional (*skip*) dan perulangan pendek (*short loops* seperti `Leucocytes → Leucocytes` atau `CRP ↔ Leucocytes`).
- **Sensitif terhadap *noise*:** Satu atau dua kejadian langka dapat mengubah matriks relasi sehingga menghasilkan *arc* atau *place* yang tidak tersambung dengan benar.
- **Tidak menjamin Soundness:** Pada log Sepsis, Alpha Miner sering berstatus **Not Sound** (terdapat *deadlock* atau token tersisa yang tidak bisa mencapai *Final Marking*) dan menghasilkan **Fitness** yang rendah.

---

### C. Inductive Miner
**Cara Kerja:**
Inductive Miner membangun model secara *top-down* dengan membagi *event log* secara rekursif menjadi **Process Tree** berstruktur blok menggunakan 4 operator utama:
1. **Sequence ($\rightarrow$):** Aktivitas berjalan berurutan.
2. **Exclusive Choice ($\times$):** Memilih salah satu cabang jalur.
3. **Parallel ($+$):** Cabang berjalan bersamaan dalam urutan bebas.
4. **Loop ($\circlearrowleft$):** Cabang dapat diulang kembali.

Process Tree tersebut kemudian dikonversi menjadi **Petri Net** dengan menambahkan *silent transition* ($\tau$) secara otomatis untuk menandai percabangan, *skip*, dan *loop*.

**Parameter `noise_threshold` (`0.00` – `1.00`):**
- **`0.00` (Baseline):** Seluruh variasi dan pengecualian di log wajib diakomodasi (tanpa pemangkasan *noise*).
- **`> 0.00` (misal `0.20`):** Jalur atau transisi yang sangat jarang muncul (*infrequent behavior*) disaring agar model lebih ringkas dan mudah dibaca.

**Kelebihan & Trade-off:**
- **Terjamin *Sound* secara matematis:** Karena dibangun dari struktur blok *Process Tree* yang valid, model Inductive Miner bebas dari *deadlock* (pada log besar/kompleks, pemeriksaan WOFLAN bisa melewati batas waktu 15 detik dan berstatus `N/A` demi menjaga UI responsif, meski struktur dasarnya tetap *sound*).
- **Fitness Sangat Tinggi (mendekati `1.000` pada `noise_threshold = 0.0`):** Mampu memutar ulang hampir seluruh atau 100% trace di log.
- **Trade-off Precision:** Pada log yang sangat bervariasi seperti Sepsis dengan `noise_threshold = 0.0`, banyaknya *silent transition* ($\tau$) untuk *skip* dan *loop* membuat model menjadi longgar (banyak jalur teoretis yang mungkin tidak muncul di log nyata), sehingga nilai **Precision** cenderung lebih rendah dibandingkan model yang lebih ketat.

---

### D. Empat Metrik Evaluasi Kualitas & Soundness
| Metrik | Rentang | Makna & Interpretasi |
| :--- | :--- | :--- |
| **Soundness** | `Sound` / `Not Sound` / `N/A` | Memeriksa apakah Petri Net sehat secara struktural (setiap proses yang dimulai dari *Initial Marking* dapat selesai bersih di *Final Marking* tanpa *deadlock* atau token tersangkut). |
| **Fitness** | `0.000` – `1.000` | Seberapa baik model dapat **memutar ulang (*replay*)** trace nyata dari event log. Nilai `1.000` berarti 100% kejadian di log dapat diterima model. |
| **Precision** | `0.000` – `1.000` | Seberapa **ketat** model membatasi perilaku. Nilai tinggi berarti model tidak mengizinkan terlalu banyak jalur fiktif yang tidak pernah terjadi di log. |
| **Generalization** | `0.000` – `1.000` | Seberapa baik model mampu menggeneralisasi pola proses tanpa *overfitting* pada sampel log tertentu. |
| **Simplicity** | `0.000` – `1.000` | Mengukur kesederhanaan struktur graf Petri Net (*place*, *transition*, *arc*). Semakin sedikit dan rapi elemen grafnya, semakin tinggi nilainya. |
