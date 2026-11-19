# BPIC17 Analyzer Desktop

Aplikasi desktop Python untuk mengimpor event log BPI Challenge 2017 (`.xes`) dan menjawab Exercise 11.7 A-E, 11.15, 11.18, dan 11.22 secara dinamis, dengan bukti case dan ekspor CSV.

## Status

Tahap 1 scaffold. Seluruh antarmuka dan modul analisis berupa stub yang siap diisi oleh masing-masing anggota.

## Kebutuhan

- Python 3.11+
- PySide6-Essentials (cukup untuk QtWidgets/QtCore; install PySide6 penuh jika perlu)
- Windows (utama), Linux/macOS didukung PySide6
- File `BPIC17.xes` dari 4TU.ResearchData (tidak di-commit)

## Instalasi

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Menjalankan aplikasi

```powershell
python main.py
```

## Menjalankan test

```powershell
pytest -q
```

Test referensi BPIC17 akan dilewati otomatis jika `data/BPIC17.xes` tidak ada.

## Dataset

Letakkan file XES BPIC17 di `data/BPIC17.xes`. File `.xes` besar tidak boleh di-commit; lihat `data/README.md` untuk sumber dan versi.

Log sintetis untuk edge case ada di `data/synthetic/` (dibuat oleh Anggota 5).

## Struktur folder

```text
src/bpic17/
  core/        loader, overview, durations, filters
  analysis/    ex_11_7, ex_11_15, ex_11_18, ex_11_22
  explorer/    case detail, search, membership
  export/      CSV summary dan cases
  gui/         PySide6 main window, workers, widgets, panels
tests/         unit test dan test referensi
docs/          PRD, plan, laporan, screenshot
data/          dataset (XES tidak di-commit)
notebooks/     prototipe PM4Py (bukan deliverable)
```

## Tim

Kelompok 5 mahasiswa. PDF instruksi menulis 4 mahasiswa; kelompok ini 5 orang dan pembagian tugas disesuaikan dengan persetujuan dosen. Lihat `docs/planning/PRD_BPIC17_Tahap1.md`.

| Anggota | Fokus | Branch | Plan |
|---|---|---|---|
| A1 | Core, loader, durations, overview, 11.22 | `feat/a1-core` | `docs/planning/PLAN_ANGGOTA_1.md` |
| A2 | `filter_contains`, 11.7 A-C, penggabung 11.7 | `feat/a2-ex117-abc` | `docs/planning/PLAN_ANGGOTA_2.md` |
| A3 | `filter_endpoint`, 11.7 D-E, Case Explorer, ekspor | `feat/a3-ex117-de-explorer` | `docs/planning/PLAN_ANGGOTA_3.md` |
| A4 | `get_complete_occurrences`, 11.15, lifecycle | `feat/a4-ex1115` | `docs/planning/PLAN_ANGGOTA_4.md` |
| A5 | 11.18, GUI PySide6, workers, integrasi, QA | `feat/a5-gui-ex1118` | `docs/planning/PLAN_ANGGOTA_5.md` |

Mulai cepat:

```powershell
git clone https://github.com/AkmalFazli27/bpic17-analyzer.git bpic17-analyzer
cd bpic17-analyzer
git checkout feat/a1-core   # ganti sesuai anggota
git pull
python -m venv .venv
.venv\\Scripts\\Activate.ps1
pip install -r requirements.txt
pytest -q
```

## Aturan penting

- Semua jawaban dihitung dari log yang dipilih pengguna; tidak ada angka hard-coded.
- Semua agregat level case, bukan level event.
- Cycle time dari trace utuh untuk case terpilih.
- Urutan event: `(case:concept:name, time:timestamp, _order)`.
- Lifecycle complete-only untuk 11.15/11.18.
- Resource kosong tidak dianggap satu resource yang sama.
- Satu file satu owner; lihat `CONTRIBUTING.md`.
