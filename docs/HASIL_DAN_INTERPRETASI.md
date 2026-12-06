# Hasil Eksperimen dan Interpretasi Kualitas Model — Sepsis Cases

> **Aturan Ketertelusuran Data**: Seluruh angka pada tabel hasil resmi wajib disalin langsung dari berkas ekspor **Catatan Eksekusi** (`JSON` / `CSV`) yang dihasilkan oleh halaman **Process Discovery** aplikasi **Process Miner**, tanpa diketik atau dikarang manual. Setiap klaim kuantitatif harus merujuk pada `run_id` di catatan eksekusi.

---

## 1. Metadata Eksekusi Log

| Atribut Eksperimen | Nilai | Sumber Ketertelusuran |
|---|---|---|
| Dataset | `Sepsis Cases - Event Log.xes.gz` | Kolom `dataset` pada ekspor Catatan Eksekusi |
| Pemetaan Kolom | `case_id=case:concept:name; activity=concept:name; timestamp=time:timestamp` | Kolom `column_mapping` pada ekspor Catatan Eksekusi |
| Filter Aktif | `Tanpa filter` (`is_filtered = False`) | Kolom `active_filters` pada ekspor Catatan Eksekusi |
| Jumlah Case Dievaluasi | `TBD: isi dari ekspor aplikasi` *(verifikasi impor log penuh: 1.050 case)* | Kolom `n_cases` pada ekspor Catatan Eksekusi |
| Jumlah Event Dievaluasi | `TBD: isi dari ekspor aplikasi` *(verifikasi impor log penuh: 15.214 event)* | Kolom `n_events` pada ekspor Catatan Eksekusi |
| Signature Data (`data_signature`) | `TBD: isi dari ekspor aplikasi` *(wajib identik antara baris Alpha dan Inductive)* | Kolom `data_signature` pada ekspor Catatan Eksekusi |
| Versi PM4Py | `TBD: isi dari ekspor aplikasi` *(lingkungan uji: 2.7.23.13)* | Kolom `pm4py_version` pada ekspor Catatan Eksekusi |

---

## 2. Tabel Hasil Evaluasi per Model

> **Status Saat Ini**: Berkas dataset `Sepsis Cases - Event Log.xes.gz` tidak disimpan di dalam repositori Git sesuai aturan kebersihan repositori, sehingga eksekusi end-to-end GUI untuk pengisian angka metrik dilakukan pada mesin lokal yang memiliki berkas dataset Sepsis. Sel yang menunggu penyalinan dari berkas ekspor aplikasi ditandai `TBD: isi dari ekspor aplikasi`.

| `run_id` | Model | Parameter | Soundness | Fitness (`log_fitness`) | Precision | Generalization | Simplicity | Waktu Discovery |
|---|---|---|---|---|---|---|---|---|
| `TBD` | Alpha Miner | `default` | `TBD: isi dari ekspor aplikasi` | `TBD: isi dari ekspor aplikasi` | `TBD: isi dari ekspor aplikasi` | `TBD: isi dari ekspor aplikasi` | `TBD: isi dari ekspor aplikasi` | `TBD: isi dari ekspor aplikasi` |
| `TBD` | Inductive Miner | `noise_threshold = 0.0` | `TBD: isi dari ekspor aplikasi` | `TBD: isi dari ekspor aplikasi` | `TBD: isi dari ekspor aplikasi` | `TBD: isi dari ekspor aplikasi` | `TBD: isi dari ekspor aplikasi` | `TBD: isi dari ekspor aplikasi` |

### Catatan Struktur Petri Net (Referensi Validasi F09 Anggota 2)
Sebagai pembanding struktural saat menjalankan ulang dari GUI, laporan validasi discovery Anggota 2 (`docs/laporan/analisis_a2_f09_discovery.md`) pada Sepsis penuh (`1.050` case, `15.214` event, PM4Py `2.7.23.13`) mencatat ukuran jaringan berikut (verifikasi kembali dengan kolom `n_places`, `n_transitions`, `n_arcs`, `initial_marking`, dan `final_marking` pada ekspor GUI):
- **Alpha Miner (`default`)**: `6` place, `16` transition, `34` arc, initial marking `start: 1`, final marking `end: 1`.
- **Inductive Miner (`noise_threshold = 0.0`)**: `39` place, `50` transition, `116` arc, initial marking `source: 1`, final marking `sink: 1`.

*(Apabila terdapat metrik yang berstatus `N/A` saat eksekusi nyata, tulis `N/A` pada sel tabel di atas—jangan pernah menulis `0`—lalu salin isi kolom `*_reason` ke tabel catatan kendala di Bagian 4.)*

---

## 3. Interpretasi Konseptual Soundness dan Empat Dimensi Kualitas

Bagian ini menyajikan analisis konseptual berdasarkan sifat teoretis algoritma **Alpha Miner** dan **Inductive Miner (`noise_threshold = 0.0`)** serta definisi evaluasi Token-Based Replay di PM4Py pada proses klinis rumah sakit seperti **Sepsis Cases** (alur IGD/rawat inap yang memiliki pengulangan pemeriksaan laboratorium seperti *Leucocytes*, *CRP*, *LacticAcid*, langkah opsional, percabangan paralel tindakan medis, dan variasi urutan antar-pasien). Setelah tabel di Bagian 2 terisi dari ekspor aplikasi, tautkan setiap poin dengan nilai aktual dan `run_id`-nya.

### 3.1 Soundness (`pm4py.check_soundness`)
- **Alpha Miner**: Algoritma Alpha membangun Petri net semata-mata dari relasi *directly-follows* lokal (`>`, `->`, `#`, `||`) tanpa transisi *silent* (`τ`). Pada event log klinis nyata seperti Sepsis, terdapat *short loops* (pengulangan aktivitas panjang 1 atau 2, misalnya pemeriksaan lab berulang), aktivitas yang dapat dilewati (*skip*), serta ketergantungan jarak jauh (*non-free-choice*). Kondisi tersebut membuat Alpha Miner kehilangan konektivitas place atau menghasilkan place dengan kondisi sinkronisasi yang bertabrakan (deadlock sebelum mencapai *final marking* atau menyisakan token di place tengah saat transisi akhir menyala), sehingga model sangat lazim berstatus **Not Sound** (atau menghasilkan transisi tanpa busur keluar/masuk pada diagnostik `check_soundness`).
  - *Kaitan hasil aktual (`run_id = TBD`)*: `TBD: isi status Sound/Not Sound beserta ringkasan diagnostik dari ekspor aplikasi`.
- **Inductive Miner (`noise_threshold = 0.0`)**: Inductive Miner menemukan *Process Tree* berstruktur blok secara rekursif (operator *sequence*, *exclusive choice*, *parallel*, dan *loop*), lalu menerjemahkan pohon tersebut menjadi workflow net menggunakan transisi *silent* (`τ`) untuk jalur masuk/keluar percabangan dan pengulangan. Secara matematis, setiap Petri net hasil terjemahan *Process Tree* dijamin bebas deadlock, bebas livelock, dan setiap *reachable marking* selalu memiliki jalur menuju *final marking* secara bersih (*proper completion*), sehingga berstatus **Sound**.
  - *Kaitan hasil aktual (`run_id = TBD`)*: `TBD: konfirmasi status Sound dari ekspor aplikasi`.

### 3.2 Fitness (`pm4py.fitness_token_based_replay` -> `log_fitness`)
- **Makna Dimensi**: Mengukur proporsi perilaku jejak (*trace*) di dalam event log yang dapat diputar ulang (*replayed*) oleh Petri net dari *initial marking* hingga *final marking* dengan penalti pada *missing tokens* (transisi dipaksa menyala tanpa token cukup) dan *remaining tokens* (token tertinggal di place saat trace berakhir).
- **Perbandingan Kedua Algoritma**:
  - Pada **Inductive Miner dengan `noise_threshold = 0.0`**, tidak ada penyaringan jejak langka (*infrequent behavior*). Seluruh potongan pohon proses harus tetap mengakomodasi semua urutan event di log (bila perlu memakai struktur *loop*/*skip* longgar), sehingga *replay fitness* secara teoretis sangat tinggi atau mencapai `1.000` (sempurna).
  - Pada **Alpha Miner**, ketiadaan transisi *silent* untuk *skip* dan kegagalan memodelkan *short loops* menyebabkan banyak transisi di log harus dipaksa menyala dengan *missing tokens* atau meninggalkan *remaining tokens*, ataupun sebaliknya menghasilkan transisi lepas tanpa place pembatas (*unconstrained transitions*) yang tampak mudah menyala tetapi gagal memenuhi kondisi akhir secara sah.
  - *Kaitan hasil aktual (`run_id = TBD` vs `run_id = TBD`)*: `TBD: bandingkan nilai log_fitness kedua model dari ekspor aplikasi`.

### 3.3 Precision (`pm4py.precision_token_based_replay`)
- **Makna Dimensi**: Mengukur seberapa ketat model membatasi perilaku hanya pada urutan yang benar-benar teramati di dalam event log (menghukum *escaping edges* / perilaku berlebih yang diizinkan model tetapi tidak pernah muncul di log, atau *underfitting*).
- **Fenomena Fitness Tinggi tetapi Precision Rendah**:
  - Pada log rumah sakit dengan ratusan varian unik seperti Sepsis, **Inductive Miner (`noise_threshold = 0.0`)** dipaksa mempertahankan 100% perilaku log termasuk kasus pengecualian klinis yang sangat jarang. Akibatnya, algoritma membentuk struktur kombinasi paralel dan *loop* dengan banyak transisi *silent* (*flower-like behavior* pada sebagian sub-proses). Model semacam ini mampu memutar ulang hampir semua trace log (**fitness tinggi**), tetapi pada setiap state membuka banyak pilihan transisi yang tidak terjadi di mayoritas kasus nyata, sehingga **precision cenderung rendah**.
  - Pada **Alpha Miner**, apabila banyak aktivitas tidak terhubung oleh place pembatas (karena relasi paralel/loop membatalkan relasi kausal `->`), transisi tersebut dapat menyala kapan saja tanpa prasyarat token, yang juga menurunkan **precision** secara drastis karena model menjadi sangat permisif.
  - *Kaitan hasil aktual (`run_id = TBD` vs `run_id = TBD`)*: `TBD: kaitkan angka precision kedua model dari ekspor aplikasi`.

### 3.4 Generalization (`pm4py.generalization_tbr`)
- **Makna Dimensi**: Mengestimasi seberapa baik model mewakili proses yang mendasarinya untuk kasus masa depan yang belum teramati (tidak sekadar menghafal log / *overfitting*). Pada implementasi Token-Based Replay PM4Py, *generalization* dihitung dari frekuensi kunjungan elemen model saat seluruh log diputar ulang: elemen model yang sering dilalui oleh banyak kejadian memberi keyakinan statistik tinggi (mendekati `1`), sedangkan elemen yang sangat jarang dilalui menurunkan nilai *generalization*.
- **Perbandingan Kedua Algoritma**: Karena Sepsis memiliki ribuan event yang berulang pada aktivitas inti (seperti *ER Registration*, *ER Triage*, *Leucocytes*, *CRP*), transisi utama pada kedua model dikunjungi ratusan hingga ribuan kali sehingga menghasilkan nilai *generalization* yang relatif tinggi; namun cabang khusus untuk aktivitas langka pada struktur Inductive Miner yang lebih besar (`50` transisi vs `16` transisi pada Alpha) akan sedikit memengaruhi rata-rata frekuensi kunjungan per transisi.
  - *Kaitan hasil aktual (`run_id = TBD` vs `run_id = TBD`)*: `TBD: kaitkan angka generalization kedua model dari ekspor aplikasi`.

### 3.5 Simplicity (`pm4py.simplicity_petri_net`)
- **Makna Dimensi**: Mengukur kesederhanaan struktural jaringan Petri net berdasarkan derajat busur rata-rata (*inverse arc degree*) per place/transition—semakin sedikit rata-rata percabangan busur yang menempel pada tiap simpul, semakin mendekati `1` nilai *simplicity*.
- **Peringatan dalam Menafsirkan Simplicity**:
  - Model dengan jumlah place sangat sedikit seperti **Alpha Miner** dapat memiliki struktur graf yang tampak ringkas di layar (`6` place, `16` transition), tetapi tiap place penghubung dapat memiliki derajat busur tinggi, atau kesederhanaannya dicapai dengan mengorbankan **soundness** (model rusak/deadlock).
  - Sebaliknya, **Inductive Miner** menambahkan place perantara dan transisi *silent* (`τ`) (`39` place, `50` transition, `116` arc) demi menjaga struktur blok yang *sound*, sehingga derajat rata-rata tiap simpul tetap terkendali meskipun ukuran visual diagram lebih lebar. Oleh sebab itu, *simplicity* tidak boleh dinilai sendirian tanpa melihat *soundness*, *fitness*, dan *precision*.
  - *Kaitan hasil aktual (`run_id = TBD` vs `run_id = TBD`)*: `TBD: kaitkan angka simplicity kedua model dari ekspor aplikasi`.

---

## 4. Catatan Kegagalan / Nilai `N/A` (Bila Ada)

| `run_id` | Model | Dimensi Berstatus `N/A` | Alasan Lengkap (`*_reason` dari Ekspor Aplikasi) |
|---|---|---|---|
| `TBD` | `TBD` | `TBD (kosongkan dengan '-' bila seluruh metrik berstatus 'ok')` | `TBD: salin langsung dari kolom *_reason berkas ekspor` |
