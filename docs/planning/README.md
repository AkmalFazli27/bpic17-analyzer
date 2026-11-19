# Planning Index — BPIC17 Analyzer

Baca dengan urutan ini:

1. `PRD_BPIC17_Tahap1.md` — apa yang dibangun, kebutuhan F01–F07, kontrak data, kriteria penerimaan.
2. `PLAN_BPIC17_Tahap1.md` — cara membangun repo, urutan merge, integrasi, release.
3. Plan anggota sesuai peran:
   - A1: `PLAN_ANGGOTA_1.md`
   - A2: `PLAN_ANGGOTA_2.md`
   - A3: `PLAN_ANGGOTA_3.md`
   - A4: `PLAN_ANGGOTA_4.md`
   - A5: `PLAN_ANGGOTA_5.md`

## Mulai cepat per anggota

```powershell
git clone https://github.com/AkmalFazli27/bpic17-analyzer.git bpic17-analyzer
cd bpic17-analyzer
git checkout feat/a1-core   # ganti sesuai anggota
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pytest -q
```

Setelah environment siap:

1. Baca PRD + master plan + plan anggota.
2. Buka file owner di plan anggota.
3. Kerjakan task pertama dengan TDD: tulis test, jalankan sampai gagal, implementasi, jalankan sampai lulus, commit.
4. Jangan mengedit file anggota lain tanpa koordinasi.
5. Buka PR kecil ke `main` setelah test lulus.

## Urutan fondasi

1. A1: `models.py`, `config.py`, `loader.py`, `durations.py`
2. A4: `get_complete_occurrences` di `core/filters.py`
3. A5: `tests/helpers.py`, `conftest.py` (sudah ada di scaffold)

Setelah ketiganya merge, A2/A3/A5 bisa mengganti stub dengan implementasi asli.

## Aturan kontrak

- `AnalysisResult` punya `details`.
- Evidence: `case_id, activity, timestamp, lifecycle, resource, position, role`.
- Urutan event: `(case:concept:name, time:timestamp, _order)`.
- Cycle time dari trace utuh.
- Complete-only untuk 11.15/11.18.
- Resource kosong tidak dianggap sama.
- Tidak ada jawaban hard-coded.
