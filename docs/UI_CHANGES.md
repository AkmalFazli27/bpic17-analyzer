# UI Changes — Process Miner

## Ringkasan

Redesign antarmuka desktop PySide6 dari tampilan lama berbasis grup widget
menjadi aplikasi process mining yang lebih konsisten, modern, dan nyaman
digunakan pada resolusi 1024x600 maupun 1440x900.

Perubahan berfokus pada presentasi visual dan tata letak. Logika analisis di
`core/`, `analysis/`, `filters/`, `export/`, `explorer/`, `gui/state.py`,
`gui/workers.py`, dan `gui/dataset_io.py` tidak diubah.

Nama aplikasi pada judul jendela berubah dari **BPIC17 Analyzer** menjadi
**Process Miner**. Halaman **General Filters** sekarang bernama **Filter**.

## Design system

Semua warna, ukuran, radius, dan tipografi terpusat di
`src/bpic17/gui/style.py`.

- `COLORS`: palet brand, surface, teks, semantik, sidebar, dan kontrol.
- `SPACING`: `xs=4`, `sm=8`, `md=12`, `lg=16`, `xl=24`.
- `RADIUS`: `sm=4`, `md=6`, `lg=10`.
- `FONTS`: ukuran page title, section title, subtitle, body, dan caption.
- `APP_NAME = "Process Miner"`, `APP_TAGLINE`, `APP_DESCRIPTION`.
- Satu QSS global melalui `get_stylesheet()` / `apply_to_app()`.

Warna utama yang dipakai:

| Token | Nilai | Penggunaan |
| --- | --- | --- |
| `primary` | `#2563EB` | Tombol utama, item navigasi aktif |
| `background` | `#F5F7FB` | Latar halaman |
| `surface` | `#FFFFFF` | Kartu, panel, tabel |
| `border` | `#E2E8F0` | Garis kartu dan pemisah |
| `text` | `#172033` | Teks utama |
| `text_muted` | `#475569` | Teks sekunder |
| `sidebar` | `#172554` | Latar sidebar |
| `success` | `#15803D` | Status berhasil / anggota filter |
| `danger` | `#B91C1C` | Aksi destruktif / error |

QSS mencakup sidebar, menu, status bar, tombol, input, tabel, tab, scrollbar,
tooltip, serta komponen khusus: `filterBadge`, `sectionCard`, `statCard`,
`emptyState`, `infoBanner`, `membershipBadge`, `resultTitle`, dan lain-lain.

## Komponen baru

| Komponen | File | Fungsi |
| --- | --- | --- |
| `PageHeader` | `widgets/page_header.py` | Judul halaman + deskripsi singkat |
| `StatCard` | `widgets/stat_card.py` | Kartu KPI dengan label, nilai, dan keterangan |
| `SectionCard` | `widgets/section_card.py` | Kartu section dengan judul dan area konten |
| `EmptyState` | `widgets/empty_state.py` | Tampilan kosong dengan aksi (mis. buka Dataset) |
| `InfoBanner` | `widgets/info_banner.py` | Banner info, sukses, dan error |
| `ExerciseShell` | `widgets/exercise_shell.py` | Kerangka konsisten untuk halaman latihan |
| `ScrollablePage` | `widgets/scroll_page.py` | Halaman scroll vertikal tanpa scrollbar horizontal |

Widget kustom yang memakai background QSS wajib mengaktifkan
`Qt.WidgetAttribute.WA_StyledBackground` agar warna latar dirender dengan benar.

## Perubahan per halaman

### Dataset

- Header halaman, kartu ringkasan dataset, dan area impor yang lebih terstruktur.
- Status validasi, peringatan, dan error ditampilkan melalui banner.
- Tetap memakai loader dan alur validasi yang lama.

### Overview

- Ringkasan KPI memakai `StatCard`.
- Tabel atribut dan aktivitas dipindahkan ke tab yang lebih rapi.
- Empty state mengarahkan pengguna untuk membuka Dataset.

### Filter

- Menggantikan label lama **General Filters** menjadi **Filter**.
- Tiga kartu KPI: Case Retention, Event Retention, dan Filter Aktif.
- Kartu **Tambah filter**, **Filter aktif**, dan **Pratinjau & audit**.
- Daftar filter aktif memakai baris ringkas dengan tombol hapus.
- Pratinjau event log dan audit step-by-step tetap tersedia dalam tab.
- Pada lebar halaman >= 1100 px, kartu tambah filter dan filter aktif
  ditampilkan berdampingan. Pada lebar lebih sempit, keduanya disusun vertikal.
- Tidak ada scrollbar horizontal; halaman dapat di-scroll vertikal.

### Explorer

- Pencarian case, tabel case, dan timeline diperbarui.
- Badge keanggotaan filter (`11.7`, `11.15`, `11.18`, `11.22`) dan ringkasan
  membership ditampilkan per case.
- Empty state menyediakan aksi langsung ke Dataset.

### Exercise 11.7 / 11.15 / 11.18 / 11.22

- Semua halaman memakai `ExerciseShell` agar struktur judul, tombol aksi,
  status, dan hasil konsisten.
- Panel hasil memakai `StatCard` dan QSS global; inline style lama dihapus.
- API dan logika analisis tidak berubah.

### Export

- Kartu ringkasan, daftar artifact, dan tombol ekspor ditata ulang.
- Feedback ekspor memakai `InfoBanner`.
- Empty state mengarahkan pengguna menjalankan Exercise 11.7 terlebih dahulu.
- Nama default ringkasan menjadi `process_mining_analysis_summary.csv`.

### About

- Menampilkan nama aplikasi, deskripsi, versi aplikasi, versi Python,
  PySide6, pandas, dan PM4Py.
- Cakupan analisis dijelaskan dalam kartu terpisah.
- Memperbaiki bug `_get_version()` yang menyebabkan `UnboundLocalError`.

## Sidebar, menu, dan status bar

- Sidebar berkelompok:
  - **DATA**: Dataset, Overview, Filter, Explorer
  - **STUDI KASUS BPIC17**: Exercise 11.7, 11.15, 11.18, 11.22
  - **LAINNYA**: Export, About
- Header sidebar menampilkan **Process Miner** dan tagline.
- Item navigasi memakai ikon Unicode, tooltip, dan label yang disimpan di
  `Qt.UserRole`.
- Navigasi programatik melalui `show_page(label)`.
- Menu **File**, **Tampilan**, dan **Bantuan** menyediakan aksi buka dataset,
  navigasi halaman, dan tentang aplikasi.
- Status bar menampilkan pesan, nama dataset, jumlah case/event, dan badge
  filter aktif.
- Ukuran minimum jendela: 1024x600.

## Perilaku responsif dan scroll

- Halaman yang berpotensi terpotong pada 1024x600 memakai
  `use_scroll_page(...)`, sehingga konten dapat di-scroll vertikal.
- Scrollbar horizontal selalu dimatikan; konten harus menyesuaikan lebar.
- `content_min_height` menjaga tinggi minimum konten saat jendela kecil.
- Halaman Filter memiliki dua mode tata letak:
  - Lebar: kartu tambah filter dan filter aktif berdampingan.
  - Sempit: kartu ditumpuk vertikal agar tidak terpotong.
- Pada 1440x900 halaman Filter tidak menampilkan scrollbar vertikal.
- Pada 1024x600 halaman Filter menampilkan scrollbar vertikal tanpa clipping
  horizontal.

## Screenshot

Screenshot sebelum dan sesudah tersedia di:

- `docs/screenshots/before/`
- `docs/screenshots/after/`

Setiap halaman diambil pada dua ukuran: `1024x600` dan `1440x900`.

| Halaman | Before | After |
| --- | --- | --- |
| Dataset | `Dataset_*.png` | `Dataset_*.png` |
| Overview | `Overview_*.png` | `Overview_*.png` |
| Filter | `General_Filters_*.png` | `Filter_*.png` |
| Explorer | `Explorer_*.png` | `Explorer_*.png` |
| Exercise 11.7 | `Exercise_11_7_*.png` | `Exercise_11_7_*.png` |
| Exercise 11.15 | `Exercise_11_15_*.png` | `Exercise_11_15_*.png` |
| Exercise 11.18 | `Exercise_11_18_*.png` | `Exercise_11_18_*.png` |
| Exercise 11.22 | `Exercise_11_22_*.png` | `Exercise_11_22_*.png` |
| Export | `Export_*.png` | `Export_*.png` |
| About | `About_*.png` | `About_*.png` |

Screenshot diambil secara offscreen dengan `QT_QPA_FONTDIR=C:\Windows\Fonts`
agar font Windows termuat.

## Verifikasi

- Test suite penuh: **252 passed, 2 skipped**.
- Test GUI yang diperbarui:
  - `tests/test_gui_main_window.py` — judul **Process Miner**, label halaman
    baru, grup navigasi, menu, dan navigasi via `show_page`.
  - `tests/test_gui_filter_panel.py` — label **Filter** dan navigasi halaman.

## File yang diubah

### Diubah

- `src/bpic17/gui/style.py`
- `src/bpic17/gui/main_window.py`
- `src/bpic17/gui/panels/about_panel.py`
- `src/bpic17/gui/panels/dataset_panel.py`
- `src/bpic17/gui/panels/ex_11_7_panel.py`
- `src/bpic17/gui/panels/ex_11_15_panel.py`
- `src/bpic17/gui/panels/ex_11_18_panel.py`
- `src/bpic17/gui/panels/ex_11_22_panel.py`
- `src/bpic17/gui/panels/explorer_panel.py`
- `src/bpic17/gui/panels/export_panel.py`
- `src/bpic17/gui/panels/filter_panel.py`
- `src/bpic17/gui/panels/overview_panel.py`
- `src/bpic17/gui/widgets/result_panel.py`
- `src/bpic17/gui/widgets/timeline_view.py`
- `tests/test_gui_filter_panel.py`
- `tests/test_gui_main_window.py`

### Baru

- `src/bpic17/gui/widgets/empty_state.py`
- `src/bpic17/gui/widgets/exercise_shell.py`
- `src/bpic17/gui/widgets/info_banner.py`
- `src/bpic17/gui/widgets/page_header.py`
- `src/bpic17/gui/widgets/scroll_page.py`
- `src/bpic17/gui/widgets/section_card.py`
- `src/bpic17/gui/widgets/stat_card.py`
- `docs/screenshots/before/`
- `docs/screenshots/after/`
- `docs/UI_CHANGES.md`

### Tidak diubah

- `src/bpic17/core/`
- `src/bpic17/analysis/`
- `src/bpic17/filters/`
- `src/bpic17/export/`
- `src/bpic17/explorer/`
- `src/bpic17/gui/state.py`
- `src/bpic17/gui/workers.py`
- `src/bpic17/gui/dataset_io.py`

## Perbaikan Lanjutan UI

### 1. Grafik Aktivitas & Histogram (`widgets/overview_charts.py`)
- Baris label pada bar chart **Top 10 Aktivitas** diperbesar tingginya agar garis bawah (`_`) dan huruf berekor (`g, j, p, q, y`) tidak terpotong.
- Nama aktivitas ditampilkan persis seperti di data dengan `ElideMiddle` jika terlalu panjang serta tooltip nama lengkap saat hover.
- Angka frekuensi di sebelah kanan bar aktivitas diperbesar (`9pt` tebal) dengan kontras warna teks utama.
- **Histogram Durasi Case** dilengkapi angka jumlah case di atas setiap batang, tooltip saat hover, sumbu Y dengan gridline tipis, serta judul sumbu **"Durasi (hari)"** dan **"Jumlah case"**.

### 2. Stat Card & Rentang Waktu (`style.py`, `widgets/stat_card.py`, `panels/overview_panel.py`, `panels/dataset_panel.py`)
- Seluruh kartu metrik utama (termasuk rentang waktu) menggunakan ukuran angka utama **26px tebal** (`QLabel[statValue="true"]`) dengan label kecil di atas.
- Rentang waktu diformat ringkas menjadi `"1 Jan 2016 – 1 Feb 2017"` dengan tooltip berisi timestamp lengkap.

### 3. Ikon SVG Sidebar & Top Bar (`widgets/icons.py`, `main_window.py`, `widgets/top_bar.py`)
- Seluruh ikon Unicode di sidebar diganti menjadi ikon garis SVG seragam (**18px**, **stroke 1.5px**) yang unik untuk setiap item menu dan otomatis menyesuaikan warna tema.
- Tombol tema pada top bar memakai ikon **matahari/bulan** SVG + tooltip kontekstual.
- Lencana jumlah filter pada top bar dan status bar disembunyikan saat jumlah filter `0`.
- Duplikasi entri **Filter** dihilangkan dari sidebar; akses filter terpusat melalui tombol **Filter** di top bar (membuka `FilterDrawer` dan tautan ke halaman **Filter**).

### 4. Halaman Varian & Kontras Tema (`panels/variants_panel.py`, `style.py`)
- Halaman **Varian** diimplementasikan menggunakan `extract_variants()` yang sudah ada (tanpa mengubah logika backend), lengkap dengan 3 kartu KPI, pencarian varian, tabel frekuensi, urutan aktivitas, dan contoh Case ID. Tanda *Segera* pada **Varian** dan **Case** dihapus.
- Token `COLORS["text_subtle"]` pada tema terang disesuaikan dari `#64748B` menjadi `#526075` sehingga rasio kontras teks sekunder di tema terang maupun gelap memenuhi minimal **4.5:1**.
- Diverifikasi dengan screenshot offscreen kedua tema (`light_*` dan `dark_*`) di `docs/screenshots/after/`.
