# Analisis A2 — Process Discovery (F09) pada Sepsis

Dokumen ini memuat metode, angka nyata, dan batasan pekerjaan Anggota 2 pada
Tahap 2: menghasilkan Petri net dengan **Alpha Miner** dan **Inductive Miner**
lewat PM4Py pada log yang sama, serta menyimpan hasilnya sebagai
`ModelResult` di state aplikasi.

## Lingkungan

| Item | Nilai |
|---|---|
| Dataset | Sepsis Cases — Event Log (4TU.ResearchData, doi:10.4121/uuid:915d2bfb-7e84-49ad-a286-dc35f063a460) |
| Berkas | `datasets/Sepsis Cases - Event Log.xes.gz` |
| PM4Py | 2.7.23.13 (versi terpasang; dicatat ulang di setiap `ModelResult`) |
| pandas | 3.1.1 |
| Python | 3.12.6 |
| Pemetaan kolom | `case:concept:name`, `concept:name`, `time:timestamp` (default `config.py`) |

Catatan versi: dokumen rencana menyebut PM4Py 2.7.23.16. Mesin pengembangan
memakai 2.7.23.13. Kode tidak bergantung pada versi minor tersebut; seluruh
tanda tangan fungsi yang dipakai sudah diverifikasi langsung pada versi
terpasang dan versi aktual dicatat di setiap hasil.

## Metode

1. Berkas `.xes.gz` diimpor lewat `bpic17.gui.dataset_io.load_dataset_file`
   (jalur yang sama dengan GUI), lalu divalidasi kontrak kolom oleh loader.
2. `prepare_log` menyalin DataFrame aktif, mengurutkan
   `case -> timestamp -> _order`, dan mengonversi menjadi `EventLog` PM4Py
   **satu kali**. Signature SHA-256 dihitung dari pemetaan kolom, jumlah
   case/event, dan isi kolom case/activity/timestamp — yaitu kolom yang
   benar-benar masuk ke `EventLog`. Perubahan pada ketiga kolom itu (termasuk
   akibat filter) selalu mengubah signature; kolom lain seperti
   `org:resource` tidak ikut di-hash karena tidak memengaruhi model.
3. `run_alpha` memanggil `pm4py.discover_petri_net_alpha` dengan parameter
   default. `run_inductive` memanggil `pm4py.discover_petri_net_inductive`
   dengan `noise_threshold=0.0`.
4. `discovery_seconds` diukur dengan `time.perf_counter()` hanya di sekitar
   pemanggilan algoritma; impor, konversi log, dan render tidak ikut dihitung.
5. Hasil disimpan per algoritma di `AppState`. Setiap perubahan dataset,
   filter, atau pemetaan kolom menaikkan `data_generation` dan membuang
   prepared log serta hasil model. Hasil yang selesai terlambat ditolak.

Tidak ada algoritma discovery atau rumus metrik yang ditulis sendiri, dan
tidak ada tuning parameter metrik.

## Hasil (log Sepsis penuh)

Reproduksi:

```powershell
.venv\Scripts\python.exe scripts/validate_a2_discovery.py
```

Keluaran aktual:

```text
Dataset: ...\datasets\Sepsis Cases - Event Log.xes.gz
Case    : 1050
Event   : 15214
Kolom   : 33 atribut
Signature awal   : 1b4bf5df698a1961c72d4da3e1b51999ec16c372fe52922d3f24d557891d9ac8
```

| Model | Parameter | Place | Transition | Arc | Initial marking | Final marking | Waktu discovery |
|---|---|---:|---:|---:|---|---|---:|
| Alpha Miner | default | 6 | 16 | 34 | `start=1` | `end=1` | 0,0172 s |
| Inductive Miner | `noise_threshold=0.0` | 39 | 50 | 116 | `source=1` | `sink=1` | 0,5348 s |

Kedua model dihasilkan dari `PreparedLog` dan signature yang sama
(`1b4bf5df...d9ac8`), sehingga log dan preprocessing identik.

### Interpretasi singkat

Alpha Miner menghasilkan model yang jauh lebih kecil dan permisif: hanya
relasi langsung yang teramati yang dimodelkan, sehingga banyak perilaku
(termasuk yang tidak ada di log) tetap "diizinkan". Inductive Miner
menghasilkan model yang lebih terstruktur dengan percabangan eksplisit,
karena membangun process tree lebih dulu. Perbedaan ukuran ini adalah
perilaku normal kedua algoritma, bukan indikasi kesalahan implementasi.

Metrik kualitas (soundness, fitness, precision, generalization, simplicity)
**bukan** bagian pekerjaan A2; perhitungannya milik A4 pada
`bpic17.mining.quality.evaluate_quality`, dan interpretasinya disusun A5.
Laporan ini sengaja tidak memuat angka metrik agar tidak ada angka karangan.

## Bukti hasil dibuang saat filter berubah

Skrip yang sama memfilter log dengan `AttributeFilter` pada activity
`Admission IC`, lalu menyiapkan log hasil filter:

```text
filter activity  : 'Admission IC'
case/event baru  : 110/3544
signature baru   : 6ed4a1dc0698b8acc1092fad08aadc59edc306fc045d106b0936e6cf652e4b20
signature berbeda: True
model lama cocok : False
log kosong       : ValueError(Log kosong: tidak ada event yang bisa diproses untuk discovery.)
```

Dua hal terbukti:

- signature berubah ketika isi log aktif berubah, sehingga
  `AppState.set_model_result` menolak hasil lama;
- filter yang menghabiskan log menghasilkan pesan error yang jelas, bukan
  Petri net kosong atau angka 0.

## Tes

| Berkas | Isi |
|---|---|
| `tests/test_mining_contract.py` | field dan validasi `PreparedLog`, `ModelResult`, `MetricValue`, `QualityReport`; `bpic17.models` tidak mengimpor PM4Py/PySide6 |
| `tests/test_mining_preprocess.py` | mapping default/dict/objek, validasi kolom, timestamp, case/activity null, log kosong, warning lifecycle, stabilitas signature, input tidak berubah, konversi sekali |
| `tests/test_mining_discovery.py` | Alpha dan Inductive, parameter, waktu discovery, pembungkusan error, helper place/transition/arc dan marking |
| `tests/test_gui_state_mining.py` | simpan prepared/model, tolak generasi dan signature basi, buang saat dataset/filter/mapping berubah |
| `tests/test_mining_sepsis_slow.py` | alur penuh Sepsis lewat `load_dataset_file` (bertanda `slow`) |

Perintah dan hasil:

```text
pytest tests/test_mining_preprocess.py -q   -> 27 passed
pytest tests/test_mining_discovery.py -q    -> 13 passed
pytest tests/test_gui_state_mining.py -q    -> 20 passed
pytest tests/test_mining_sepsis_slow.py -q  -> 4 passed
```

## Batas dan risiko

- **Render Petri net (F10)** dan ekspor PNG/SVG milik A3
  (`mining/render.py`, `gui/widgets/petri_view.py`). A2 hanya menyediakan
  model dan helper teks (jumlah place/transition/arc, isi marking).
- **Soundness dan metrik (F11, F12)** milik A4. `evaluate_quality` sudah
  tersedia di `mining/quality.py` dan otomatis memakai kontrak di
  `bpic17.models` setelah kontrak A2 ada.
- **Halaman Discovery dan navigasi** milik A5 (`gui/panels/discovery_panel.py`,
  `gui/main_window.py`). A2 menyediakan backend dan state yang siap dipakai;
  halaman GUI tidak dibuat di branch ini agar tidak menimpa file A5.
- `ColumnMapping` milik A1 belum ada di `main` saat pekerjaan ini dibuat.
  `normalize_mapping` menerima objek apa pun dengan atribut `case_id`,
  `activity`, `timestamp`, sehingga integrasi nanti tidak memerlukan
  perubahan modul A2.
- Alpha Miner pada log besar bisa menghasilkan model sangat permisif.
  Aplikasi tetap menampilkannya apa adanya; kualitas model dinilai lewat
  metrik A4, bukan dengan mengubah algoritma.
